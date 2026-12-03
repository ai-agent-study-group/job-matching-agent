import type { Metadata } from "next";
import { cache } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, MapPin } from "lucide-react";
import { VerdictBadge } from "@/components/match/VerdictBadge";
import {
  KIND,
  countMet,
  formatScore,
  groupByKind,
} from "@/domain/match/labels";
import { CompanyLogo } from "@/components/shared/CompanyLogo";
import { MOCK_CARD, MockAlert, MockBadge } from "@/components/shared/MockAlert";
import { IS_MOCK, getMatch } from "@/data/match/mock";
import { cn } from "@/utils/style";

type Params = Promise<{ source: string; id: string }>;

// metadata와 페이지가 같은 요청 안에서 한 번만 가져오게 함 (fetch로 바뀌어도 요청 1번)
const loadMatch = cache(getMatch);

/**
 * 공고 제목으로 상세 페이지 metadata를 만듭니다. 개인 매칭 결과라 색인에서 뺍니다.
 * @param {object} props - 라우트 props
 * @param {Params} props.params - 공고 출처 · id
 * @returns {Promise<Metadata>} 페이지 metadata
 */
export const generateMetadata = async ({
  params,
}: {
  params: Params;
}): Promise<Metadata> => {
  const { source, id } = await params;
  const match = await loadMatch(source, id);
  return {
    title: match ? match.posting.title : "매칭 결과",
    description: match
      ? `${match.posting.company} · ${match.posting.title} 공고의 요건별 판정과 근거`
      : undefined,
    robots: { index: false },
  };
};

/**
 * 공고 하나의 매칭 결과(요건별 판정 · 근거)를 렌더합니다. 없으면 404를 냅니다.
 * @param {object} props - 라우트 props
 * @param {Params} props.params - 공고 출처 · id
 * @returns {Promise<JSX.Element>} 공고 상세 페이지
 */
export default async function MatchDetailPage({ params }: { params: Params }) {
  const { source, id } = await params;
  const match = await loadMatch(source, id);
  if (!match) notFound();
  const { posting, result } = match;

  return (
    <main id="main" className="page-shell max-w-3xl py-6">
      {IS_MOCK && <MockAlert />}
      <Link
        href="/matches"
        className="mb-3 inline-flex items-center gap-1 text-sm font-semibold text-muted-foreground hover:text-primary"
      >
        <ArrowLeft size={16} aria-hidden /> 매칭 결과
      </Link>

      <section className={cn("soft-card p-6", IS_MOCK && MOCK_CARD)}>
        <div className="flex items-start gap-4">
          <CompanyLogo name={posting.company} className="size-16" />
          <div className="min-w-0 flex-1">
            <p className="text-sm">{posting.company}</p>
            <h1 className="mt-0.5 text-2xl font-semibold">{posting.title}</h1>
            <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground">
              <MapPin className="size-3.5" aria-hidden />
              {posting.location}
            </p>
            {IS_MOCK && (
              <div className="mt-2">
                <MockBadge />
              </div>
            )}
          </div>
          <div className="shrink-0 text-right">
            <p className="text-3xl font-semibold text-primary">
              {formatScore(result.score)}
            </p>
            <p className="text-xs text-muted-foreground">적합도</p>
          </div>
        </div>
        <p className="mt-4 border-t border-border pt-4 text-sm text-muted-foreground">
          {result.checks.length}개 항목 중 {countMet(result.checks)}개 충족
        </p>
      </section>

      <div className="mt-3 grid gap-3">
        {groupByKind(result.checks).map((group) => (
          <section key={group.kind} className="soft-card p-6">
            <h2 className="mb-2 text-xl font-semibold">{KIND[group.kind]}</h2>
            <ul className="divide-y divide-border">
              {group.checks.map((c, i) => (
                <li key={i} className="flex items-start gap-3 py-3 last:pb-0">
                  <VerdictBadge verdict={c.verdict} />
                  <div className="min-w-0 text-sm">
                    <p className="font-medium">{c.target}</p>
                    {c.evidence && (
                      <blockquote className="mt-2 rounded-md bg-muted px-3 py-2 text-muted-foreground">
                        <span className="sr-only">근거가 된 이력서 문장: </span>
                        {c.evidence}
                      </blockquote>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </main>
  );
}
