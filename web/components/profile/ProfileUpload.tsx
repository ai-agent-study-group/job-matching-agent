"use client";

import { useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { CircleAlert, FileText, X } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import {
  RESUME_FILE_EXTENSIONS,
  RESUME_FILE_MAX_SIZE_MB,
  RESUME_FILE_TYPES_LABEL,
  RESUME_MAX_LENGTH,
  SAMPLE_RESUME,
} from "@/constants/profile";
import { PROFILE_ERRORS, apiErrorMessage } from "@/domain/api-error";
import { resumeFileError, resumeTextError } from "@/domain/profile/resume";
import { postProfile } from "@/lib/api/profile";
import { JobSearch } from "./JobSearch";
import { Loading } from "./Loading";
import { ProfileView } from "./ProfileView";

/**
 * 이력서 글 · 파일을 받아 프로필을 만들고, 만든 프로필과 공고 찾기를 보여 줍니다. `POST /api/profile`을 부릅니다.
 * @returns {JSX.Element} 이력서 입력과 프로필 화면
 */
export const ProfileUpload = () => {
  const [text, setText] = useState(SAMPLE_RESUME);
  const [file, setFile] = useState<File | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const { mutate, data, error, isPending, submittedAt } = useMutation({
    mutationFn: postProfile,
  });

  const resume = file ?? text.trim();
  // 보낼 가치가 없는 글 · BE가 막을 파일은 요청 전에 막음
  const textError = file ? null : resumeTextError(text);
  const fileError = file ? resumeFileError(file) : null;
  const clearFile = () => {
    setFile(null);
    if (fileInput.current) fileInput.current.value = "";
  };

  return (
    <div className="grid items-start gap-6 lg:grid-cols-3">
      {/* 입력: 모바일은 위, 넓은 화면은 오른쪽 */}
      <aside className="soft-card p-5 lg:sticky lg:top-20 lg:order-2">
        <form
          className="grid gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (!textError && !fileError) mutate(resume);
          }}
        >
          <h2 className="text-base font-semibold">이력서 입력</h2>
          <div className="grid gap-1.5">
            <Label htmlFor="resume-text" className="font-semibold">
              이력서 글
            </Label>
            <p className="text-xs text-muted-foreground">
              예시 이력서가 들어 있습니다. 지우고 내 이력서를 붙여 넣으세요.
            </p>
            <Textarea
              id="resume-text"
              rows={10}
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={!!file}
              placeholder="이력서 내용을 붙여 넣으세요"
              className="text-sm"
              aria-invalid={!!textError}
              aria-describedby="resume-text-status"
            />
            <div
              id="resume-text-status"
              className="flex justify-between gap-3 text-xs"
            >
              <p className="text-destructive" aria-live="polite">
                {textError}
              </p>
              <p className="shrink-0 text-muted-foreground tabular-nums">
                {text.trim().length.toLocaleString("ko-KR")} /{" "}
                {RESUME_MAX_LENGTH.toLocaleString("ko-KR")}자
              </p>
            </div>
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="resume-file" className="font-semibold">
              또는 파일 ({RESUME_FILE_TYPES_LABEL}, {RESUME_FILE_MAX_SIZE_MB}MB
              이하)
            </Label>
            <div className="flex gap-2">
              <Input
                id="resume-file"
                ref={fileInput}
                type="file"
                accept={RESUME_FILE_EXTENSIONS.join(",")}
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                aria-invalid={!!fileError}
                aria-describedby="resume-file-status"
              />
              {file && (
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={clearFile}
                  aria-label="파일 지우기"
                >
                  <X aria-hidden />
                </Button>
              )}
            </div>
            <p
              id="resume-file-status"
              className="text-xs text-destructive"
              aria-live="polite"
            >
              {fileError}
            </p>
          </div>
          <Button
            type="submit"
            disabled={!!textError || !!fileError || isPending}
            className="rounded-full"
          >
            {isPending && <Spinner />}
            프로필 만들기
          </Button>
        </form>
        {error && (
          <Alert variant="destructive" className="mt-4">
            <CircleAlert aria-hidden />
            <AlertTitle>프로필 만들기 실패</AlertTitle>
            <AlertDescription>
              {apiErrorMessage(error, PROFILE_ERRORS)}
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => mutate(resume)}
                disabled={!!textError || !!fileError}
                className="mt-2 rounded-full"
              >
                다시 시도
              </Button>
            </AlertDescription>
          </Alert>
        )}
      </aside>

      <div className="grid gap-3 lg:order-1 lg:col-span-2">
        {isPending && (
          <div className="soft-card">
            <Loading title="이력서를 분석하는 중" />
          </div>
        )}
        {!isPending && data && (
          <>
            <ProfileView profile={data} />
            {/* 새 프로필이 오면 지난 검색 결과를 지움 */}
            <JobSearch key={submittedAt} profile={data} />
          </>
        )}
        {!isPending && !data && (
          <div className="soft-card flex flex-col items-center gap-3 px-6 py-16 text-center">
            <FileText className="size-10 text-muted-foreground" aria-hidden />
            <p className="text-lg font-semibold">아직 프로필이 없습니다</p>
            <p className="max-w-sm text-sm text-muted-foreground">
              이력서를 넣고 프로필 만들기를 누르면 경력 · 학력 · 기술을 정리해
              보여 줍니다.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
