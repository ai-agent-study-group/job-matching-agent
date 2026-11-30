import { Building2 } from "lucide-react";
import { cn } from "@/utils/style";

/**
 * 회사 로고 자리를 보여 줍니다. 로고 이미지가 없어 첫 글자를 쓰고, 회사가 없으면 건물 아이콘을 씁니다.
 * @param {object} props - 컴포넌트 props
 * @param {string | null} [props.name] - 회사 이름
 * @param {string} [props.className] - 크기 등 덧붙일 클래스
 * @returns {JSX.Element} 로고 자리
 */
export const CompanyLogo = ({
  name,
  className,
}: {
  name?: string | null;
  className?: string;
}) => (
  <span
    aria-hidden
    className={cn(
      "flex size-12 shrink-0 items-center justify-center rounded-sm border border-border bg-muted text-lg font-semibold text-muted-foreground",
      className,
    )}
  >
    {name?.trim()[0]?.toUpperCase() ?? <Building2 className="size-5" />}
  </span>
);
