import { GraduationCap, UserRound } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { CompanyLogo } from "@/components/shared/CompanyLogo";
import {
  formatDate,
  formatMonths,
  formatPeriod,
  languageLabel,
  languageLevelLabel,
  seniorityLabel,
} from "@/domain/profile/labels";
import type { Profile } from "@/lib/api-types/schemas";

/**
 * 섹션에 항목이 없을 때 안내 문구를 보여 줍니다.
 * @returns {JSX.Element} 빈 항목 안내
 */
const Empty = () => (
  <p className="text-sm text-muted-foreground">이력서에 없음</p>
);

/**
 * 제목이 있는 프로필 카드 하나를 보여 줍니다.
 * @param {object} props - 컴포넌트 props
 * @param {string} props.title - 카드 제목
 * @param {React.ReactNode} props.children - 카드 내용
 * @returns {JSX.Element} 프로필 카드
 */
const Section = ({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) => (
  <section className="soft-card p-6">
    <h2 className="mb-4 text-xl font-semibold">{title}</h2>
    {children}
  </section>
);

/**
 * 이력서에서 뽑은 프로필(요약 · 경력 · 학력 · 기술)을 보여 줍니다.
 * @param {object} props - 컴포넌트 props
 * @param {Profile} props.profile - `POST /api/profile` 응답
 * @returns {JSX.Element} 프로필 화면
 */
export const ProfileView = ({ profile }: { profile: Profile }) => {
  // end가 null이면 재직 중 (BE Experience.end). LLM이 돌려주는 순서는 보장되지 않아 [0]을 쓰지 않음
  const currentCompany = profile.experiences.find(
    (e) => e.end == null && e.company,
  )?.company;

  return (
    <div className="grid gap-3">
      {/* 상단 카드: 커버 · 아바타 · 헤드라인. 이름 · 연락처는 일부러 받지 않음 */}
      <section className="soft-card overflow-hidden">
        <div className="h-24 bg-brand-subtle" />
        <div className="px-6 pb-6">
          <span className="-mt-12 flex size-24 items-center justify-center rounded-full border-4 border-card bg-muted text-muted-foreground">
            <UserRound className="size-12" aria-hidden />
          </span>
          <p className="mt-3 text-2xl font-semibold">
            {seniorityLabel(profile.seniority)}
          </p>
          <p className="mt-1 text-muted-foreground">
            경력 {formatMonths(profile.months_of_experience)}
            {currentCompany && ` · ${currentCompany}`}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {profile.languages.map((l, i) => (
              <Badge
                key={`${l.code}-${i}`}
                variant="secondary"
                className="rounded-full"
              >
                {languageLabel(l.code)} · {languageLevelLabel(l.level ?? null)}
              </Badge>
            ))}
          </div>
        </div>
      </section>

      <Section title="경력">
        {profile.experiences.length === 0 && <Empty />}
        <ul className="divide-y divide-border">
          {profile.experiences.map((e, i) => (
            <li key={i} className="flex gap-3 py-4 first:pt-0 last:pb-0">
              <CompanyLogo name={e.company} />
              <div className="min-w-0">
                <h3 className="font-semibold">{e.title}</h3>
                {e.company && <p className="text-sm">{e.company}</p>}
                <p className="text-sm text-muted-foreground">
                  {formatPeriod(e.start ?? null, e.end ?? null)}
                </p>
                {(e.highlights ?? []).length > 0 && (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                    {(e.highlights ?? []).map((h, j) => (
                      <li key={j}>{h.text}</li>
                    ))}
                  </ul>
                )}
              </div>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="학력">
        {profile.educations.length === 0 && <Empty />}
        <ul className="divide-y divide-border">
          {profile.educations.map((ed, i) => (
            <li key={i} className="flex gap-3 py-4 first:pt-0 last:pb-0">
              <span
                aria-hidden
                className="flex size-12 shrink-0 items-center justify-center rounded-sm border border-border bg-muted text-muted-foreground"
              >
                <GraduationCap className="size-5" />
              </span>
              <div>
                <h3 className="font-semibold">{ed.degree}</h3>
                {ed.subject && <p className="text-sm">{ed.subject}</p>}
                <p className="text-sm text-muted-foreground">
                  {ed.end ? `${formatDate(ed.end)} 졸업` : "재학 중"}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="기술">
        {profile.skills.length === 0 && <Empty />}
        <div className="flex flex-wrap gap-2">
          {profile.skills.map((s) => (
            <Badge key={s} variant="outline" className="rounded-full px-3 py-1">
              {s}
            </Badge>
          ))}
        </div>
      </Section>
    </div>
  );
};
