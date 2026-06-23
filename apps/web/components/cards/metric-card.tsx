import type { LucideIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type MetricCardProps = {
  title: string;
  value: string | number;
  description: string;
  icon?: LucideIcon;
  status?: "neutral" | "success" | "warning" | "critical";
};

const statusVariant = {
  neutral: "secondary",
  success: "success",
  warning: "warning",
  critical: "critical"
} as const;

export function MetricCard({
  title,
  value,
  description,
  icon: Icon,
  status = "neutral"
}: MetricCardProps) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-3">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
        {Icon ? (
          <div className="rounded-md bg-secondary p-2 text-muted-foreground">
            <Icon className="h-4 w-4" />
          </div>
        ) : null}
      </CardHeader>
      <CardContent>
        <div className="flex items-baseline justify-between gap-3">
          <p className="font-mono text-2xl font-semibold">{value}</p>
          <Badge variant={statusVariant[status]}>{status}</Badge>
        </div>
        <p className="mt-3 text-sm text-muted-foreground">{description}</p>
      </CardContent>
    </Card>
  );
}

