import { Link } from "@tanstack/react-router";

import logo from "@/assets/sathark-mark.png.asset.json";
import { cn } from "@/lib/utils";

const sizes = {
  sm: "h-7 w-7",
  md: "h-9 w-9",
  lg: "h-12 w-12",
  xl: "h-20 w-20",
} as const;

export function LogoMark({ size = "md", className }: { size?: keyof typeof sizes; className?: string }) {
  return (
    <img
      src={logo.url}
      alt="SATHARK emblem"
      className={cn(sizes[size], "object-contain drop-shadow-sm", className)}
    />
  );
}

export function Wordmark({
  size = "md",
  withTagline = true,
  className,
}: {
  size?: "sm" | "md" | "lg";
  withTagline?: boolean;
  className?: string;
}) {
  return (
    <span className={cn("flex min-w-0 flex-col leading-none", className)}>
      <span
        className={cn(
          "font-semibold tracking-[0.16em] text-foreground",
          size === "sm" && "text-sm",
          size === "md" && "text-base",
          size === "lg" && "text-2xl",
        )}
      >
        SATHARK
      </span>
      {withTagline ? (
        <span
          className={cn(
            "truncate text-muted-foreground",
            size === "lg" ? "mt-1.5 text-xs tracking-wide" : "mt-1 text-[10px] tracking-wide",
          )}
        >
          Smarter Grievances. Smarter Governance
        </span>
      ) : null}
    </span>
  );
}

export function BrandLock({
  to = "/",
  size = "md",
  withTagline = true,
  className,
}: {
  to?: string;
  size?: "sm" | "md" | "lg";
  withTagline?: boolean;
  className?: string;
}) {
  return (
    <Link to={to} className={cn("flex items-center gap-3 outline-none", className)}>
      <LogoMark size={size === "lg" ? "lg" : size === "sm" ? "sm" : "md"} />
      <Wordmark size={size} withTagline={withTagline} />
    </Link>
  );
}