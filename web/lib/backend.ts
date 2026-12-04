import "server-only";
import { redirect } from "next/navigation";
import { withAuth } from "@workos-inc/authkit-nextjs";
import { isWorkosConfigured } from "@/lib/workos-env";

// LLM 응답(/api/profile · /api/search)이 30초를 넘길 수 있어 충분한 여유를 둠
const DEFAULT_BACKEND_TIMEOUT_MS = 120_000;

/**
 * 백엔드 기본 URL을 읽어 끝 슬래시를 제거해 반환합니다.
 * @returns {string} 백엔드 베이스 URL
 */
const getBackendBaseUrl = (): string => {
  const raw = process.env.BACKEND_URL ?? "http://localhost:8000";
  return raw.replace(/\/+$/, "");
};

export interface FetchBackendOptions extends RequestInit {
  /**
   * 백엔드가 401을 반환할 때 서버에서 `/login`으로 이동할지 여부.
   * - Server Component / Server Action: true (기본값)
   * - Next.js Route Handler(`app/api/.../route.ts`): false로 두고 401 응답을 그대로 반환한다.
   */
  redirectOn401?: boolean;
}

/**
 * 백엔드(`/api/*`)를 부르는 서버 전용 공용 함수입니다.
 * WorkOS가 설정된 경우 현재 세션의 access token을 꺼내 `Authorization: Bearer` 헤더를 붙입니다.
 * @param {string} path - 호출할 백엔드 경로 (예: `"/api/profile"`)
 * @param {FetchBackendOptions} [options={}] - fetch 옵션과 401 리다이렉트 설정
 * @returns {Promise<Response>} 백엔드 fetch 응답
 */
export const fetchBackend = async (
  path: string,
  options: FetchBackendOptions = {},
): Promise<Response> => {
  const {
    redirectOn401 = true,
    headers: initHeaders,
    cache,
    signal,
    ...rest
  } = options;
  const workosConfigured = isWorkosConfigured();
  const accessToken = workosConfigured
    ? (await withAuth()).accessToken
    : undefined;

  const headers = new Headers(initHeaders);
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const timeoutSignal = AbortSignal.timeout(DEFAULT_BACKEND_TIMEOUT_MS);
  const combinedSignal = signal
    ? AbortSignal.any([signal, timeoutSignal])
    : timeoutSignal;

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const response = await fetch(`${getBackendBaseUrl()}${normalizedPath}`, {
    ...rest,
    headers,
    cache: cache ?? "no-store",
    signal: combinedSignal,
  });

  // 이미 토큰을 보냈는데 거부(401)된 경우 /login 왕복 루프를 막기 위해 리다이렉트하지 않음
  if (
    response.status === 401 &&
    redirectOn401 &&
    workosConfigured &&
    !accessToken
  ) {
    redirect("/login");
  }

  return response;
};
