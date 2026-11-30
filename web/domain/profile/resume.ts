import {
  RESUME_FILE_EXTENSIONS,
  RESUME_FILE_MAX_SIZE,
  RESUME_FILE_MAX_SIZE_MB,
  RESUME_FILE_TYPES_LABEL,
  RESUME_MAX_LENGTH,
  RESUME_MIN_LENGTH,
} from "@/constants/profile";

/**
 * 이력서 글을 보내기 전에 길이를 검사합니다.
 * @param {string} text - 이력서 글
 * @returns {string | null} 문제가 없으면 null, 있으면 화면에 띄울 문구
 * @example
 * resumeTextError(""); // "이력서 내용을 붙여 넣어 주세요."
 */
export const resumeTextError = (text: string): string | null => {
  const length = text.trim().length;
  if (length === 0) return "이력서 내용을 붙여 넣어 주세요.";
  if (length < RESUME_MIN_LENGTH)
    return `이력서 내용이 너무 짧습니다. ${RESUME_MIN_LENGTH}자 이상 넣어 주세요.`;
  if (length > RESUME_MAX_LENGTH)
    return `이력서 내용이 너무 깁니다. ${RESUME_MAX_LENGTH.toLocaleString("ko-KR")}자 이하로 줄여 주세요.`;
  return null;
};

/**
 * 이력서 파일을 보내기 전에 BE와 같은 기준(확장자 · 크기)으로 검사합니다. 글을 뽑을 수 있는지는 BE가 봅니다.
 * @param {File} file - 고른 파일
 * @returns {string | null} 문제가 없으면 null, 있으면 화면에 띄울 문구
 */
export const resumeFileError = (file: File): string | null => {
  const name = file.name.toLowerCase();
  if (!RESUME_FILE_EXTENSIONS.some((ext) => name.endsWith(ext)))
    return `${RESUME_FILE_TYPES_LABEL} 파일만 올릴 수 있습니다.`;
  if (file.size === 0) return "빈 파일입니다.";
  if (file.size > RESUME_FILE_MAX_SIZE)
    return `파일은 ${RESUME_FILE_MAX_SIZE_MB}MB 이하만 올릴 수 있습니다.`;
  return null;
};
