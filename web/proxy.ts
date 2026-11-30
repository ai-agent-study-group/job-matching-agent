import { authkitProxy } from "@workos-inc/authkit-nextjs";

/** 정적 애셋을 제외한 모든 요청에서 WorkOS 세션을 확인 · 갱신합니다. */
const proxy = authkitProxy();

export default proxy;

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|icon.svg|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)",
  ],
};
