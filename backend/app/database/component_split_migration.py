"""Component split migration skeleton.

Moves legacy mixed component data to split resource/simulation tables.
"""
import json

from sqlalchemy import select

from .sqlite import (
    async_session,
    ComponentCategoryModel,
    ComponentModel,
    ComponentVersionModel,
    ScenarioModel,
    ResourceComponentCategoryModel,
    ResourceComponentModel,
    SimulationComponentCategoryModel,
    SimulationComponentModel,
    SimulationComponentVersionModel,
)


async def migrate_component_split_data() -> None:
    """Idempotent migration skeleton for split component tables."""
    async with async_session() as session:
        try:
            category_result = await session.execute(select(ComponentCategoryModel))
            categories = category_result.scalars().all()

            for category in categories:
                if category.type == "image_source":
                    existing = await session.get(ResourceComponentCategoryModel, category.id)
                    if existing:
                        continue
                    session.add(
                        ResourceComponentCategoryModel(
                            id=category.id,
                            name=category.name,
                            code=category.code,
                            icon=category.icon,
                            icon_color=category.icon_color,
                            parent_id=category.parent_id,
                            sort_order=category.sort_order,
                            component_count=category.component_count,
                            is_builtin=category.is_builtin,
                            created_at=category.created_at,
                            updated_at=category.updated_at,
                        )
                    )
                elif category.type == "scenario":
                    existing = await session.get(SimulationComponentCategoryModel, category.id)
                    if existing:
                        continue
                    session.add(
                        SimulationComponentCategoryModel(
                            id=category.id,
                            name=category.name,
                            code=category.code,
                            icon=category.icon,
                            icon_color=category.icon_color,
                            parent_id=category.parent_id,
                            sort_order=category.sort_order,
                            component_count=category.component_count,
                            is_builtin=category.is_builtin,
                            created_at=category.created_at,
                            updated_at=category.updated_at,
                        )
                    )

            component_result = await session.execute(select(ComponentModel))
            components = component_result.scalars().all()
            component_type_map = {component.id: component.type for component in components}

            for component in components:
                raw_definition = json.loads(component.definition) if component.definition else {}
                if component.type == "image_source":
                    existing = await session.get(ResourceComponentModel, component.id)
                    if existing:
                        continue
                    resource_definition = {
                        "properties": raw_definition.get("properties", [])
                    }
                    session.add(
                        ResourceComponentModel(
                            id=component.id,
                            name=component.name,
                            code=component.code,
                            description=component.description,
                            icon=component.icon,
                            icon_color=component.icon_color,
                            category_id=component.category_id,
                            status=component.status,
                            version=component.version,
                            definition=json.dumps(resource_definition, ensure_ascii=False),
                            is_builtin=component.is_builtin,
                            created_at=component.created_at,
                            updated_at=component.updated_at,
                        )
                    )
                elif component.type == "scenario":
                    existing = await session.get(SimulationComponentModel, component.id)
                    if existing:
                        continue
                    session.add(
                        SimulationComponentModel(
                            id=component.id,
                            name=component.name,
                            code=component.code,
                            description=component.description,
                            icon=component.icon,
                            icon_color=component.icon_color,
                            background_color=component.background_color,
                            title_color=component.title_color,
                            title_position=component.title_position,
                            category_id=component.category_id,
                            scope=component.scope or "common",
                            status=component.status,
                            version=component.version,
                            definition=component.definition,
                            is_builtin=component.is_builtin,
                            created_at=component.created_at,
                            updated_at=component.updated_at,
                        )
                    )

            version_result = await session.execute(select(ComponentVersionModel))
            versions = version_result.scalars().all()
            for version in versions:
                if component_type_map.get(version.component_id) != "scenario":
                    continue
                existing = await session.get(SimulationComponentVersionModel, version.id)
                if existing:
                    continue
                session.add(
                    SimulationComponentVersionModel(
                        id=version.id,
                        component_id=version.component_id,
                        version=version.version,
                        change_summary=version.change_summary,
                        definition=version.definition,
                        created_at=version.created_at,
                    )
                )

            scenario_result = await session.execute(select(ScenarioModel))
            scenarios = scenario_result.scalars().all()
            for scenario in scenarios:
                config = json.loads(scenario.config) if scenario.config else {}
                if not isinstance(config, dict):
                    config = {}

                legacy_components = config.get("components")
                sim_flow = config.get("simFlow")

                if isinstance(legacy_components, list) and not isinstance(sim_flow, list):
                    config["simFlow"] = legacy_components

                if "components" in config:
                    del config["components"]

                if not isinstance(config.get("initFlow"), list):
                    config["initFlow"] = []
                if not isinstance(config.get("simFlow"), list):
                    config["simFlow"] = []

                scenario.config = json.dumps(config, ensure_ascii=False)

            await session.commit()
        except Exception:
            await session.rollback()
            raise
