import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../../lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
  {
    variants: {
      variant: {
        default: "border-border bg-panel-2 text-text",
        muted: "border-border bg-panel-2 text-muted",
        info: "border-info/30 bg-info-soft text-info",
        ok: "border-ok/30 bg-ok-soft text-ok",
        accent: "border-accent/30 bg-accent-soft text-accent",
        danger: "border-danger/30 bg-danger-soft text-danger",
        outline: "border-border text-muted",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { badgeVariants };