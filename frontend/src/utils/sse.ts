/**
 * SSE (Server-Sent Events) utility for real-time updates
 */

export interface SSEMessage {
  type: string
  data: any
  timestamp: string
}

export type SSEMessageHandler = (message: SSEMessage) => void

export class SSEClient {
  private eventSource: EventSource | null = null
  private url: string
  private handlers: Map<string, SSEMessageHandler[]> = new Map()
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000

  constructor(url: string) {
    this.url = url
  }

  connect(): void {
    if (this.eventSource) {
      this.disconnect()
    }

    this.eventSource = new EventSource(this.url)

    this.eventSource.onopen = () => {
      console.log('[SSE] Connected to', this.url)
      this.reconnectAttempts = 0
    }

    this.eventSource.onmessage = (event) => {
      try {
        const message: SSEMessage = JSON.parse(event.data)
        this.dispatchMessage(message)
      } catch (e) {
        console.error('[SSE] Failed to parse message:', e)
      }
    }

    this.eventSource.onerror = (error) => {
      console.error('[SSE] Connection error:', error)
      this.handleReconnect()
    }
  }

  disconnect(): void {
    if (this.eventSource) {
      this.eventSource.close()
      this.eventSource = null
      console.log('[SSE] Disconnected')
    }
  }

  on(eventType: string, handler: SSEMessageHandler): void {
    if (!this.handlers.has(eventType)) {
      this.handlers.set(eventType, [])
    }
    this.handlers.get(eventType)!.push(handler)
  }

  off(eventType: string, handler?: SSEMessageHandler): void {
    if (!handler) {
      this.handlers.delete(eventType)
    } else {
      const handlers = this.handlers.get(eventType)
      if (handlers) {
        const index = handlers.indexOf(handler)
        if (index > -1) {
          handlers.splice(index, 1)
        }
      }
    }
  }

  private dispatchMessage(message: SSEMessage): void {
    // Dispatch to specific type handlers
    const handlers = this.handlers.get(message.type)
    if (handlers) {
      handlers.forEach(handler => handler(message))
    }

    // Dispatch to wildcard handlers
    const wildcardHandlers = this.handlers.get('*')
    if (wildcardHandlers) {
      wildcardHandlers.forEach(handler => handler(message))
    }
  }

  private handleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('[SSE] Max reconnect attempts reached')
      return
    }

    this.reconnectAttempts++
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)
    
    console.log(`[SSE] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`)
    
    setTimeout(() => {
      this.connect()
    }, delay)
  }
}

// Singleton instance for component SSE
let componentSSE: SSEClient | null = null

export function getComponentSSE(): SSEClient {
  if (!componentSSE) {
    componentSSE = new SSEClient('/api/sse/components')
  }
  return componentSSE
}

export function disconnectComponentSSE(): void {
  if (componentSSE) {
    componentSSE.disconnect()
    componentSSE = null
  }
}
