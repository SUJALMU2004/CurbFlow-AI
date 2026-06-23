import { Activity, Server } from "lucide-react";

import { Badge } from "@/components/ui/badge";

export function AppHeader() {
  return (
    <header className="border-b bg-white/90 px-4 py-3 backdrop-blur lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Phase 1 Foundation</p>
          <h1 className="text-lg font-semibold tracking-normal">Parking-Induced Congestion Intelligence</h1>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="secondary" className="gap-1">
            <Server className="h-3.5 w-3.5" />
            Local API
          </Badge>
          <Badge variant="success" className="gap-1">
            <Activity className="h-3.5 w-3.5" />
            Mappls Ready
          </Badge>
        </div>
      </div>
    </header>
  );
}

