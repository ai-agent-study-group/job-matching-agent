"use client";

import { useMutation } from "@tanstack/react-query";
import { CircleAlert, Search } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { CompanyLogo } from "@/components/shared/CompanyLogo";
import { SEARCH_ERRORS, apiErrorMessage } from "@/domain/api-error";
import type { Profile } from "@/lib/api-types/schemas";
import { postSearch } from "@/lib/api/search";
import { Loading } from "./Loading";

/**
 * 프로필로 공고를 찾아 목록을 보여 줍니다. `POST /api/search`를 부릅니다.
 * @param {object} props - 컴포넌트 props
 * @param {Profile} props.profile - 검색에 보낼 프로필
 * @returns {JSX.Element} 추천 공고 카드
 */
export const JobSearch = ({ profile }: { profile: Profile }) => {
  const { mutate, data, error, isPending } = useMutation({
    mutationFn: postSearch,
  });
  // job_titles가 비면 BE가 422를 냄 (#79) → 보내지 않음
  const canSearch = profile.job_titles.length > 0;
  // ponytail: 조건 고르기 화면(#97) 전이라 조건은 비워 보냄 (빈 목록 = 모든 고용 형태 · 근무 방식)
  const search = () => mutate({ profile, conditions: {} });

  return (
    <section className="soft-card p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">추천 공고</h2>
          <p className="text-sm text-muted-foreground">
            {canSearch
              ? `${profile.job_titles.join(" · ")} 공고를 찾습니다.`
              : "이력서에서 직무명을 찾지 못해 검색할 수 없습니다. 직무가 드러나게 이력서를 고쳐 다시 만들어 주세요."}
          </p>
        </div>
        <Button
          onClick={search}
          disabled={!canSearch || isPending}
          className="rounded-full"
        >
          {isPending ? <Spinner /> : <Search aria-hidden />}
          공고 찾기
        </Button>
      </div>

      {isPending && <Loading title="공고를 찾는 중" />}
      {error && (
        <Alert variant="destructive" className="mt-4">
          <CircleAlert aria-hidden />
          <AlertTitle>공고 찾기 실패</AlertTitle>
          <AlertDescription>
            {apiErrorMessage(error, SEARCH_ERRORS)}
            <Button
              variant="outline"
              size="sm"
              onClick={search}
              className="mt-2 rounded-full"
            >
              다시 시도
            </Button>
          </AlertDescription>
        </Alert>
      )}
      {data?.length === 0 && (
        <p className="mt-4 text-sm text-muted-foreground">
          맞는 공고를 찾지 못했습니다.
        </p>
      )}
      {data && data.length > 0 && (
        <ul className="mt-4 divide-y divide-border border-t border-border">
          {data.map((p) => (
            <li key={`${p.source}/${p.id}`} className="flex gap-3 py-4">
              <CompanyLogo name={p.company} />
              <div className="min-w-0">
                <h3 className="font-semibold text-primary">{p.title}</h3>
                <p className="text-sm">{p.company}</p>
                <p className="text-sm text-muted-foreground">{p.location}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};
