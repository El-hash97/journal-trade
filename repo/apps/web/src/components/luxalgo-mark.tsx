// Journal-Trade brand mark (cropped from logo/logo.png). Export name kept so
// existing imports stay untouched.
import { cn } from "@/lib/utils";

export function LuxAlgoMark({ className }: { className?: string }) {
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src="/brand-mark.png"
      alt="Journal-Trade"
      className={cn("rounded-[5px] object-contain", className)}
    />
  );
}
