import { ClientOnly } from "@tanstack/react-router";
import { Suspense, lazy } from "react";
import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";
import type { GeoMapProps } from "./map-types";

const MapCanvas = lazy(() => import("./MapCanvas"));

function MapSkeleton({ height, className }: { height: number; className?: string }) {
  return (
    <div
      className={cn("grid place-items-center rounded-2xl border border-border bg-muted/60", className)}
      style={{ height }}
    >
      <span className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading OpenStreetMap layer…
      </span>
    </div>
  );
}

export function GeoMap(props: GeoMapProps) {
  const height = props.height ?? 420;
  return (
    <ClientOnly fallback={<MapSkeleton height={height} className={props.className} />}>
      <Suspense fallback={<MapSkeleton height={height} className={props.className} />}>
        <MapCanvas {...props} />
      </Suspense>
    </ClientOnly>
  );
}