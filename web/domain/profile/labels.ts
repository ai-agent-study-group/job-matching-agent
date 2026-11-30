import type { components } from "@/lib/api-types/api.generated";

export type Profile = components["schemas"]["Profile-Output"];

const SENIORITY: Record<string, string> = {
  intern: "인턴",
  junior: "주니어",
  mid: "미드",
  senior: "시니어",
  lead: "리드",
};

const LANGUAGE_LEVEL: Record<string, string> = {
  basic: "기초",
  good: "능숙",
  fluent: "유창",
  native: "원어민",
};

// ISO 639-1. 표에 없는 코드는 그대로 보여 줌
const LANGUAGE: Record<string, string> = {
  de: "독일어",
  en: "영어",
  ko: "한국어",
  fr: "프랑스어",
  es: "스페인어",
  it: "이탈리아어",
  ja: "일본어",
  zh: "중국어",
};

/**
 * 경력 수준 코드를 화면 이름으로 바꿉니다. 표에 없으면 코드 그대로, 없으면 "알 수 없음".
 * @param {string | null} code - 경력 수준 코드
 * @returns {string} 화면 이름
 * @example
 * seniorityLabel("senior"); // "시니어"
 */
export const seniorityLabel = (code: string | null) =>
  code ? (SENIORITY[code] ?? code) : "알 수 없음";

/**
 * ISO 639-1 언어 코드를 화면 이름으로 바꿉니다. 표에 없으면 코드 그대로.
 * @param {string} code - 언어 코드
 * @returns {string} 언어 이름
 * @example
 * languageLabel("de"); // "독일어"
 */
export const languageLabel = (code: string) => LANGUAGE[code] ?? code;

/**
 * 언어 수준 코드를 화면 이름으로 바꿉니다.
 * @param {string | null} level - 언어 수준 코드
 * @returns {string} 화면 이름
 * @example
 * languageLevelLabel("fluent"); // "유창"
 */
export const languageLevelLabel = (level: string | null) =>
  level ? (LANGUAGE_LEVEL[level] ?? level) : "수준 미기재";

/**
 * 이력서 날짜를 화면 형식으로 바꿉니다. 그 밖의 글은 그대로 둡니다.
 * @param {string} value - "2023-01" 또는 "2020" 형식 날짜
 * @returns {string} 화면 날짜
 * @example
 * formatDate("2023-1"); // "2023.01"
 */
export const formatDate = (value: string) =>
  value.replace(
    /^(\d{4})-(\d{1,2})$/,
    (_, y, m) => `${y}.${m.padStart(2, "0")}`,
  );

/**
 * 시작 · 끝 날짜로 기간 글자를 만듭니다. 끝이 없으면 진행 중 문구를 씁니다.
 * @param {string | null} start - 시작 날짜
 * @param {string | null} end - 끝 날짜
 * @param {string} [ongoing="재직 중"] - 끝이 없을 때 문구
 * @returns {string} 기간 글자
 * @example
 * formatPeriod("2020-03", null); // "2020.03 – 재직 중"
 */
export const formatPeriod = (
  start: string | null,
  end: string | null,
  ongoing = "재직 중",
) => `${start ? formatDate(start) : "?"} – ${end ? formatDate(end) : ongoing}`;

/**
 * 개월 수를 "N년 M개월" 글자로 바꿉니다.
 * @param {number} months - 개월 수
 * @returns {string} 기간 글자
 * @example
 * formatMonths(75); // "6년 3개월"
 */
export const formatMonths = (months: number) => {
  const years = Math.floor(months / 12);
  const rest = months % 12;
  if (years === 0) return `${rest}개월`;
  return rest === 0 ? `${years}년` : `${years}년 ${rest}개월`;
};
