const AUTH_REDIRECT_KEY = "auth-redirected-at";
const AUTH_REDIRECT_COOLDOWN_MS = 60_000;

/**
 * 로그인 성공 시 저장해 둔 401 리다이렉트 쿨다운 기록을 지웁니다.
 * @returns {void}
 */
export const clearAuthRedirectCooldown = (): void => {
  if (typeof window !== "undefined") {
    sessionStorage.removeItem(AUTH_REDIRECT_KEY);
  }
};

/** 실패한 API 응답. 화면 문구는 domain/api-error.ts가 상태 코드로 고름 */
export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`HTTP ${status}`);
    this.name = "ApiError";
  }
}

/**
 * 응답이 실패면 상태 코드를 담은 ApiError를 던집니다.
 * 비로그인·만료 세션으로 인한 401 응답(`x-auth-action: login`)이면 로그인 화면(`/login`)으로 이동합니다.
 * @param {Response} res - fetch 응답
 * @returns {Promise<void>} 성공이면 그대로 끝남
 * @throws {ApiError} 응답이 실패일 때
 */
export const throwIfFailed = async (res: Response): Promise<void> => {
  if (res.ok) {
    clearAuthRedirectCooldown();
    return;
  }
  if (
    res.status === 401 &&
    typeof window !== "undefined" &&
    res.headers.get("x-auth-action") === "login"
  ) {
    // 직전에 이미 로그인으로 보냈는데 세션 없이 또 401이면 루프로 보고 에러 화면에 맡김
    const last = Number(sessionStorage.getItem(AUTH_REDIRECT_KEY) ?? 0);
    if (Date.now() - last > AUTH_REDIRECT_COOLDOWN_MS) {
      sessionStorage.setItem(AUTH_REDIRECT_KEY, String(Date.now()));
      const returnTo = `${window.location.pathname}${window.location.search}`;
      // /login은 외부 WorkOS로 리다이렉트하는 Route Handler라 router.push 대신 전체 페이지 이동이 필요함
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign(`/login?returnTo=${encodeURIComponent(returnTo)}`);
    }
  }
  throw new ApiError(res.status);
};
