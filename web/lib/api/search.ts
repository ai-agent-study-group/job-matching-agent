import type { components } from "@/lib/api-types/api.generated";
import { throwIfFailed } from "./error";

type Profile = components["schemas"]["Profile-Output"];
export type JobPosting = components["schemas"]["JobPosting"];

/**
 * 프로필에 맞는 공고를 `POST /api/search`로 찾습니다. /api/profile 응답을 그대로 보내도 됩니다(BE가 계산 필드를 버림).
 * @param {Profile} profile - 검색에 쓸 프로필
 * @returns {Promise<JobPosting[]>} 찾은 공고
 * @throws {Error} 요청이 실패하면 상태 코드에 맞는 문구
 */
export const postSearch = async (profile: Profile): Promise<JobPosting[]> => {
  const res = await fetch("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  await throwIfFailed(res);
  return res.json();
};
