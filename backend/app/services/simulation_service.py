"""
Simulation service - handles simulation execution
"""
import asyncio
import importlib
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from loguru import logger

from sqlalchemy import update

from ..config import settings
from ..database.sqlite import SimulationModel, async_session


_running_simulations: Dict[str, Any] = {}
_simulation_engine_cls = None


def _get_simulation_engine_class():
    global _simulation_engine_cls
    if _simulation_engine_cls is not None:
        return _simulation_engine_cls

    package_root = settings.BASE_DIR / "packages" / "simulation-core"
    package_root_str = str(package_root)
    inserted = False
    if package_root_str not in sys.path:
        sys.path.insert(0, package_root_str)
        inserted = True

    try:
        module = importlib.import_module("simulation_core.engine.simulation_engine")
        _simulation_engine_cls = module.SimulationEngine
        return _simulation_engine_cls
    finally:
        if inserted:
            try:
                sys.path.remove(package_root_str)
            except ValueError:
                pass


def get_running_simulation(simulation_id: str) -> Optional[Any]:
    return _running_simulations.get(simulation_id)


def pause_simulation(simulation_id: str) -> bool:
    engine = _running_simulations.get(simulation_id)
    if engine and engine.is_running:
        engine.pause()
        return True
    return False


def resume_simulation(simulation_id: str) -> bool:
    engine = _running_simulations.get(simulation_id)
    if engine and engine.is_running:
        engine.resume()
        return True
    return False


def stop_simulation(simulation_id: str) -> bool:
    engine = _running_simulations.get(simulation_id)
    if engine and engine.is_running:
        engine.stop()
        return True
    return False


def get_simulation_runtime_status(simulation_id: str) -> Optional[Dict[str, Any]]:
    engine = _running_simulations.get(simulation_id)
    if engine:
        return engine.get_status()
    return None


async def update_simulation_status(
    simulation_id: str,
    status: str = None,
    progress: int = None,
    error_message: str = None,
    started_at: datetime = None,
    completed_at: datetime = None
):
    """Update simulation status in database"""
    async with async_session() as session:
        values = {}
        if status is not None:
            values["status"] = status
        if progress is not None:
            values["progress"] = progress
        if error_message is not None:
            values["error_message"] = error_message
        if started_at is not None:
            values["started_at"] = started_at
        if completed_at is not None:
            values["completed_at"] = completed_at

        if values:
            await session.execute(
                update(SimulationModel)
                .where(SimulationModel.id == simulation_id)
                .values(**values)
            )
            await session.commit()


def run_simulation_task(
    simulation_id: str,
    scenario_config: Dict[str, Any],
    duration: int,
    result_path: str
):
    """Run simulation task (called in background)"""
    asyncio.run(_run_simulation_async(
        simulation_id, scenario_config, duration, result_path
    ))


async def _run_simulation_async(
    simulation_id: str,
    scenario_config: Dict[str, Any],
    duration: int,
    result_path: str
):
    logger.info(f"Starting simulation {simulation_id}")

    engine = None
    try:
        await update_simulation_status(
            simulation_id,
            status="running",
            progress=0,
            started_at=datetime.utcnow()
        )

        result_dir = Path(result_path)
        result_dir.mkdir(parents=True, exist_ok=True)
        (result_dir / "hourly").mkdir(exist_ok=True)
        (result_dir / "entities").mkdir(exist_ok=True)

        simulation_engine_cls = _get_simulation_engine_class()
        engine = simulation_engine_cls(
            config=scenario_config,
            duration=duration,
            step_size=scenario_config.get("stepSize"),
            result_path=result_path
        )

        _running_simulations[simulation_id] = engine

        async def progress_callback(current_time: int, total_time: int):
            progress = int((current_time / total_time) * 100)
            status = "paused" if engine.is_paused else "running"
            await update_simulation_status(simulation_id, status=status, progress=progress)

        engine.set_progress_callback(progress_callback)

        await engine.run()

        final_status = "stopped" if engine._stop_requested else "completed"
        await update_simulation_status(
            simulation_id,
            status=final_status,
            progress=100 if not engine._stop_requested else engine.get_status()["progress"],
            completed_at=datetime.utcnow()
        )

        logger.info(f"Simulation {simulation_id} {final_status}")

    except Exception as e:
        logger.error(f"Simulation {simulation_id} failed: {str(e)}")
        await update_simulation_status(
            simulation_id,
            status="failed",
            error_message=str(e),
            completed_at=datetime.utcnow()
        )
    finally:
        if simulation_id in _running_simulations:
            del _running_simulations[simulation_id]
