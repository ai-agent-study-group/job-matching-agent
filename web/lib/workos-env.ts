import "server-only";

const REDIRECT_URI_KEY = "NEXT_PUBLIC_WORKOS_REDIRECT_URI";
const MIN_COOKIE_PASSWORD_LENGTH = 32;

/**
 * 빌드 타임 인라인 값 또는 런타임 환경 변수에서 유효한 WorkOS Redirect URI를 읽습니다.
 * @returns {string | undefined} 유효한 URL 문자열, 없거나 형식이 잘못되면 undefined
 */
export const getWorkosRedirectUri = (): string | undefined => {
  const value =
    process.env[REDIRECT_URI_KEY] ||
    process.env.NEXT_PUBLIC_WORKOS_REDIRECT_URI;
  if (!value) return undefined;
  try {
    new URL(value);
    return value;
  } catch {
    return undefined;
  }
};

/**
 * WorkOS AuthKit 동작에 필요한 서버 환경 변수가 모두 설정됐는지 확인합니다.
 * 미설정 상태에서는 로그인 UI와 토큰 주입을 건너뛰어 로컬 개발을 막지 않습니다.
 * @returns {boolean} WorkOS 로그인 사용 가능 여부
 */
export const isWorkosConfigured = (): boolean => {
  const clientId = process.env.WORKOS_CLIENT_ID;
  const cookiePassword = process.env.WORKOS_COOKIE_PASSWORD;
  const redirectUri = getWorkosRedirectUri();

  return Boolean(
    clientId &&
    cookiePassword &&
    cookiePassword.length >= MIN_COOKIE_PASSWORD_LENGTH &&
    redirectUri,
  );
};
