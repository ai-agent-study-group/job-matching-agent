"use server";

import { signOut, withAuth } from "@workos-inc/authkit-nextjs";
import { isWorkosConfigured } from "@/lib/workos-env";

export interface AuthStatus {
  enabled: boolean;
  email: string | null;
}

/**
 * 현재 WorkOS 설정 여부와 로그인한 사용자 이메일을 반환합니다.
 * @returns {Promise<AuthStatus>} 인증 활성화 여부와 사용자 이메일
 */
export const getAuthStatusAction = async (): Promise<AuthStatus> => {
  if (!isWorkosConfigured()) {
    return { enabled: false, email: null };
  }
  const { user } = await withAuth();
  return { enabled: true, email: user?.email ?? null };
};

/**
 * 현재 WorkOS 세션을 종료하고 Sign-out redirect 주소로 이동합니다.
 * @returns {Promise<never>} WorkOS 로그아웃 URL 리다이렉트
 */
export const signOutAction = async () => {
  if (!isWorkosConfigured()) return;
  await signOut();
};
