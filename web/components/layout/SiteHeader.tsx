import Link from "next/link";
import { BriefcaseBusiness, FileSearch, House, UserRound } from "lucide-react";
import { SITE_NAME } from "@/constants/site";
import { AuthMenu } from "./AuthMenu";
import { NavLink } from "./NavLink";

/**
 * 로고와 주 메뉴, 로그인/로그아웃 버튼이 있는 상단 헤더를 보여 줍니다.
 * @returns {JSX.Element} 사이트 헤더
 */
export const SiteHeader = () => {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-card">
      <div className="page-shell flex h-14 items-center justify-between gap-3">
        <Link
          href="/"
          className="flex items-center gap-2"
          aria-label={`${SITE_NAME} 홈`}
        >
          <span className="flex size-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <FileSearch size={20} />
          </span>
          <span className="hidden text-sm font-semibold tracking-tight sm:inline">
            {SITE_NAME}
          </span>
        </Link>
        <div className="flex items-center gap-3">
          <nav aria-label="주 메뉴" className="flex items-center">
            <NavLink
              href="/"
              icon={<House className="size-5" aria-hidden />}
              label="홈"
            />
            <NavLink
              href="/profile"
              icon={<UserRound className="size-5" aria-hidden />}
              label="내 프로필"
            />
            <NavLink
              href="/matches"
              icon={<BriefcaseBusiness className="size-5" aria-hidden />}
              label="매칭 결과"
            />
          </nav>
          <AuthMenu />
        </div>
      </div>
    </header>
  );
};
