import { useEffect, useState } from 'react'
import { Activity, RefreshCw } from 'lucide-react'
import { api } from '../services/api'
import type { ConnectionStatus } from '../types/atgr'

export default function BackendStatus({ zh = false }: {
  zh?: boolean
}) {
  const [status, setStatus] =
    useState<ConnectionStatus>('checking')

  async function checkConnection() {
    setStatus('checking')

    try {
      await api.health()
      setStatus('connected')
    } catch {
      setStatus('offline')
    }
  }

  useEffect(() => {
    void checkConnection()
  }, [])

  const labels = {
    checking: zh ? '正在连接' : 'Checking connection',
    connected: zh ? '引擎已连接' : 'Engine connected',
    offline: zh ? '离线演示模式' : 'Offline demonstration',
    error: zh ? '连接错误' : 'Connection error'
  }

  return (
    <div className={`backend-status ${status}`}>
      <Activity size={15}/>
      <span className="status-light"/>
      <span>{labels[status]}</span>
      <button
        onClick={checkConnection}
        disabled={status === 'checking'}
        aria-label={zh ? '检查后端连接' : 'Check backend connection'}
      >
        <RefreshCw size={14}/>
      </button>
    </div>
  )
}
