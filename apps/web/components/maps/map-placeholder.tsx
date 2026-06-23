import { MapPinned } from "lucide-react";

type MapPlaceholderProps = {
  message?: string;
};

export function MapPlaceholder({
  message = "Mappls static key is not configured. Add NEXT_PUBLIC_MAPPLS_STATIC_KEY to enable the live map."
}: MapPlaceholderProps) {
  return (
    <div className="flex min-h-[520px] items-center justify-center rounded-lg border border-dashed bg-white p-8 text-center">
      <div className="max-w-md">
        <MapPinned className="mx-auto h-10 w-10 text-primary" />
        <p className="mt-4 text-base font-semibold">MapmyIndia / Mappls map placeholder</p>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">{message}</p>
        <p className="mt-5 text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">
          Powered by Mappls
        </p>
      </div>
    </div>
  );
}
