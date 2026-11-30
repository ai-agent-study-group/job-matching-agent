"use server";

import { signOut } from "@workos-inc/authkit-nextjs";

/**
 * 현재 WorkOS 세션을 종료하고 Sign-out redirect 주소로 이동합니다.
 * @returns {Promise<never>} WorkOS 로그아웃 URL 리다이렉트
 */
export const signOutAction = async () => {
  await signOut();
};
