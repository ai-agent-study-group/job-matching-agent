import {
  RESUME_FILE_MAX_SIZE_MB,
  RESUME_FILE_TYPES_LABEL,
} from "@/constants/profile";
import { ApiError } from "@/lib/api/error";

type Messages = Partial<Record<number, string>>;

// 모든 API 공통. BE detail은 영어라 상태 코드로 한국어 문구를 고름 (BE: src/adapter/inbound/api/error.py)
const COMMON: Messages = {
  401: "인증이 필요하거나 로그인 토큰이 거부되었습니다. 다시 로그인하거나 설정을 확인해 주세요.",
  500: "서버에서 오류가 났습니다. 백엔드가 켜져 있는지 확인하고 다시 시도해 주세요.",
  502: "AI 처리 중 오류가 났습니다. 다시 시도해 주세요.",
  503: "AI 요청이 많아 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.",
  504: "AI 응답이 너무 늦습니다. 잠시 뒤 다시 시도해 주세요.",
};

/** POST /api/profile 전용 문구 */
export const PROFILE_ERRORS: Messages = {
  413: `파일은 ${RESUME_FILE_MAX_SIZE_MB}MB 이하만 올릴 수 있습니다.`,
  415: `${RESUME_FILE_TYPES_LABEL} 파일만 올릴 수 있습니다. 파일 형식을 확인해 주세요.`,
  // 파일이면 글을 뽑지 못한 경우(스캔본 · 암호 걸린 PDF 등)도 422
  422: "보낸 내용을 읽지 못했습니다. 글을 확인하거나, 글자를 복사할 수 있는 파일을 올려 주세요.",
};

/** POST /api/search 전용 문구 */
export const SEARCH_ERRORS: Messages = {
  422: "검색 조건을 서버가 읽지 못했습니다. 프로필을 다시 만들어 주세요.",
};

/**
 * 요청 에러를 화면에 띄울 한국어 문구로 바꿉니다. API 응답 에러면 오류 코드를 붙입니다.
 * @param {Error} error - 요청에서 난 에러
 * @param {Messages} [messages={}] - 그 API 전용 문구 (공통 문구보다 먼저 봄)
 * @returns {string} 화면 문구
 * @example
 * apiErrorMessage(new ApiError(503)); // "AI 요청이 많아 ... (오류 코드 503)"
 */
export const apiErrorMessage = (error: Error, messages: Messages = {}) => {
  // fetch 자체가 실패(서버에 닿지 못함)하면 TypeError
  if (!(error instanceof ApiError))
    return "서버에 연결하지 못했습니다. 네트워크와 백엔드를 확인하고 다시 시도해 주세요.";
  const text =
    messages[error.status] ?? COMMON[error.status] ?? "요청에 실패했습니다.";
  // 코드를 같이 보여 줘야 BE 로그 · Swagger와 맞춰 보기 쉬움
  return `${text} (오류 코드 ${error.status})`;
};
