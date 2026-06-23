import { BarChart3 } from "lucide-react";

export function EmptyChart() {
  return (
    <div className="flex min-h-64 items-center justify-center rounded-lg border border-dashed bg-white p-8 text-center">
      <div>
        <BarChart3 className="mx-auto h-8 w-8 text-muted-foreground" />
        <p className="mt-3 text-sm font-medium">Chart layer pending</p>
        <p className="mt-1 text-sm text-muted-foreground">
          Phase 2+ analytics will populate this surface.
        </p>
      </div>
    </div>
  );
}

