import { CheckCircle2, CircleDashed, CircleHelp, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { VERDICT } from "@/domain/match/labels";
import type { Check } from "@/lib/api-types/schemas";
import { cn } from "@/utils/style";

const STYLE: Record<
  Check["verdict"],
  { icon: typeof CheckCircle2; className: string }
> = {
  met: { icon: CheckCircle2, className: "bg-success/10 text-success" },
  partial: { icon: CircleDashed, className: "bg-warning/10 text-warning" },
  unmet: { icon: XCircle, className: "bg-destructive/10 text-destructive" },
  unknown: { icon: CircleHelp, className: "bg-muted text-muted-foreground" },
};

/**
 * 요건 판정(충족 · 부분 충족 · 미충족 · 확인 불가)을 아이콘과 글자로 보여 줍니다.
 * @param {object} props - 컴포넌트 props
 * @param {Check["verdict"]} props.verdict - 요건 판정 코드
 * @returns {JSX.Element} 판정 배지
 */
export const VerdictBadge = ({ verdict }: { verdict: Check["verdict"] }) => {
  const { icon: Icon, className } = STYLE[verdict];
  return (
    <Badge className={cn("shrink-0 gap-1 rounded-full", className)}>
      <Icon aria-hidden />
      {VERDICT[verdict]}
    </Badge>
  );
};
