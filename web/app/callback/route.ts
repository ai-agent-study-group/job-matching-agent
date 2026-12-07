import { NextResponse, type NextRequest } from "next/server";
import { handleAuth } from "@workos-inc/authkit-nextjs";
import { getWorkosRedirectUri, isWorkosConfigured } from "@/lib/workos-env";

/**
 * `NEXT_PUBLIC_WORKOS_REDIRECT_URI`에서 origin을 추출합니다.
 * 컨테이너(`0.0.0.0:$PORT`) 환경에서도 공개 도메인으로 돌아가도록 `baseURL`로 씁니다.
 * @returns {string | undefined} 공개 origin, 환경 변수가 없으면 undefined
 */
const getBaseURL = (): string | undefined => {
  const redirectUri = getWorkosRedirectUri();
  if (!redirectUri) {
    return undefined;
  }
  return new URL(redirectUri).origin;
};

/**
 * WorkOS OAuth 콜백 요청을 처리해 세션 쿠키를 저장하고 홈으로 리다이렉트합니다.
 * @param {NextRequest} request - WorkOS 콜백 GET 요청
 * @returns {Promise<Response>} 세션 쿠키와 리다이렉트 응답
 */
export const GET = (request: NextRequest) => {
  if (!isWorkosConfigured()) {
    return NextResponse.json(
      { detail: "WorkOS authentication is not configured" },
      { status: 503 },
    );
  }
  return handleAuth({
    returnPathname: "/",
    baseURL: getBaseURL(),
  })(request);
};
