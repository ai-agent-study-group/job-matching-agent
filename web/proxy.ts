import {
  NextResponse,
  type NextFetchEvent,
  type NextRequest,
} from "next/server";
import { authkitProxy } from "@workos-inc/authkit-nextjs";
import { getWorkosRedirectUri, isWorkosConfigured } from "@/lib/workos-env";

/**
 * WorkOS 환경 변수가 설정된 경우에만 세션을 확인 · 갱신합니다.
 * 미설정 로컬 환경에서는 요청을 그대로 통과시켜 앱이 에러 없이 열리게 합니다.
 * @param {NextRequest} request - 들어온 요청
 * @param {NextFetchEvent} event - Next.js fetch 이벤트
 * @returns {Response | Promise<Response>} 프록시 응답
 */
export default function proxy(request: NextRequest, event: NextFetchEvent) {
  if (!isWorkosConfigured()) {
    return NextResponse.next();
  }
  return authkitProxy({ redirectUri: getWorkosRedirectUri() })(request, event);
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|icon.svg|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)",
  ],
};
