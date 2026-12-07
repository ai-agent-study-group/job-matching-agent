"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { Button } from "@/components/ui/button";
import { clearAuthRedirectCooldown } from "@/lib/api/error";
import {
  getAuthStatusAction,
  signOutAction,
  type AuthStatus,
} from "@/lib/auth";

/**
 * WorkOS 설정이 활성화된 경우 헤더 우측에 로그인 · 이메일 · 로그아웃 버튼을 보여 줍니다.
 * @returns {JSX.Element | null} 인증 UI 또는 미설정 시 null
 */
export const AuthMenu = () => {
  const pathname = usePathname();
  const [status, setStatus] = useState<AuthStatus | null>(null);

  useEffect(() => {
    let active = true;
    void getAuthStatusAction().then((next) => {
      if (!active) return;
      if (next.email) {
        clearAuthRedirectCooldown();
      }
      setStatus(next);
    });
    return () => {
      active = false;
    };
  }, [pathname]);

  if (!status?.enabled) return null;

  if (status.email) {
    return (
      <div className="flex items-center gap-2">
        <span className="hidden text-xs text-muted-foreground md:inline">
          {status.email}
        </span>
        <form action={signOutAction}>
          <Button type="submit" variant="outline" size="sm">
            로그아웃
          </Button>
        </form>
      </div>
    );
  }

  return (
    <Button asChild size="sm">
      <a href="/login">로그인</a>
    </Button>
  );
};
