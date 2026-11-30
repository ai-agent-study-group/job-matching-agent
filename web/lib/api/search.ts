import type { JobPosting, JobSearch } from "@/lib/api-types/schemas";
import { throwIfFailed } from "./error";

/**
 * 프로필과 조건에 맞는 공고를 `POST /api/search`로 찾습니다. 프로필은 /api/profile 응답을 그대로 보내도 됩니다(BE가 계산 필드를 버림).
 * @param {JobSearch} search - 프로필(직무명 하나 이상 필요) + 조건
 * @returns {Promise<JobPosting[]>} 찾은 공고
 * @throws {ApiError} 요청이 실패하면 상태 코드를 담아
 */
export const postSearch = async (search: JobSearch): Promise<JobPosting[]> => {
  const res = await fetch("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(search),
  });
  await throwIfFailed(res);
  return res.json();
};
