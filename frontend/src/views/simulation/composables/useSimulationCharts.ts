import { computed } from "vue"
import type { Ref } from "vue"
import type { SimulationStatistics, SimulationHourlyData } from "@/types"

export function useSimulationCharts(statistics: Ref<SimulationStatistics>) {
  const chartOption = computed(() => {
    const hourly = statistics.value.hourlyStats || []
    const categories = hourly.map((h: SimulationHourlyData, idx: number) => h.hour ?? idx)
    const arrivals = hourly.map((h: SimulationHourlyData) => h.arrivals ?? 0)
    const departures = hourly.map((h: SimulationHourlyData) => h.departures ?? 0)
    const entityCount = hourly.map((h: SimulationHourlyData) => h.entityCount ?? 0)

    return {
      tooltip: { 
        trigger: "axis", 
        backgroundColor: 'rgba(0,0,0,0.8)', 
        borderColor: '#333', 
        textStyle: { color: '#fff' } 
      },
      legend: { 
        data: ["Arrivals", "Departures", "Entities"], 
        textStyle: { color: '#aaa' } 
      },
      grid: { 
        left: '3%', 
        right: '4%', 
        bottom: '3%', 
        containLabel: true 
      },
      xAxis: { 
        type: "category", 
        data: categories, 
        axisLabel: { color: '#aaa' }, 
        axisLine: { lineStyle: { color: '#333' } } 
      },
      yAxis: { 
        type: "value", 
        splitLine: { lineStyle: { color: '#333', type: 'dashed' } }, 
        axisLabel: { color: '#aaa' } 
      },
      series: [
        {
          name: "Arrivals",
          type: "line",
          data: arrivals,
          smooth: true,
          itemStyle: { color: '#1770E5' }
        },
        {
          name: "Departures",
          type: "line",
          data: departures,
          smooth: true,
          itemStyle: { color: '#F09217' }
        },
        {
          name: "Entities",
          type: "line",
          data: entityCount,
          smooth: true,
          itemStyle: { color: '#36B35E' }
        }
      ],
      backgroundColor: 'transparent'
    }
  })

  return {
    chartOption
  }
}
