import { Zap } from 'lucide-react'

export function Logo() {
  return (
    <div className="flex items-center space-x-2">
      <div className="bg-blue-600 p-2 rounded-lg">
        <Zap className="h-6 w-6 text-white" />
      </div>
      <div>
        <h1 className="text-xl font-bold text-gray-900">DataProc</h1>
        <p className="text-xs text-gray-500">Upgrade Platform</p>
      </div>
    </div>
  )
}
