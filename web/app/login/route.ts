import { NextResponse, type NextRequest } from "next/server";
import { getSignInUrl } from "@workos-inc/authkit-nextjs";
import { getWorkosRedirectUri, isWorkosConfigured } from "@/lib/workos-env";

/**
 * Open Redirect를 막기 위해 동일 오리진 상대 경로인지 확인합니다.
 * @param {string | null} value - 쿼리에서 읽은 returnTo 경로
 * @returns {string | undefined} 안전한 상대 경로, 유효하지 않으면 undefined
 */
const getSafeReturnTo = (value: string | null): string | undefined => {
  if (!value || !value.startsWith("/") || value.startsWith("//")) {
    return undefined;
  }
  return value;
};

/**
 * PKCE 쿠키를 발급하고 WorkOS 로그인 URL로 리다이렉트합니다.
 * @param {NextRequest} request - 로그인 요청
 * @returns {Promise<NextResponse>} WorkOS AuthKit 리다이렉트 응답
 */
export const GET = async (request: NextRequest) => {
  if (!isWorkosConfigured()) {
    return NextResponse.json(
      { detail: "WorkOS authentication is not configured" },
      { status: 503 },
    );
  }
  const returnTo = getSafeReturnTo(
    request.nextUrl.searchParams.get("returnTo"),
  );
  const signInUrl = await getSignInUrl({
    redirectUri: getWorkosRedirectUri(),
    ...(returnTo ? { returnTo } : {}),
  });
  return NextResponse.redirect(signInUrl, {
    headers: {
      "cache-control":
        "private, no-cache, no-store, must-revalidate, max-age=0",
    },
  });
};
