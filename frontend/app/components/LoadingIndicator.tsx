'use client';

interface LoadingIndicatorProps {
  progress: { completed: number; total: number; percent: number };
}

export default function LoadingIndicator({ progress }: LoadingIndicatorProps) {
  return (
    <div className="mb-6 p-4 bg-white border rounded-lg">
      <div className="flex items-center gap-4">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        <div className="flex-1">
          <div className="text-sm font-medium text-gray-700 mb-1">
            Loading props... {progress.completed}/{progress.total} ({progress.percent}%)
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-blue-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress.percent}%` }}
            ></div>
          </div>
        </div>
      </div>
    </div>
  );
}

