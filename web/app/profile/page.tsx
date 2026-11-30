import type { Metadata } from "next";
import { ProfileUpload } from "@/components/profile/ProfileUpload";

// 개인 이력서를 다루는 화면이라 색인에서 뺌 (TECH.md SEO)
export const metadata: Metadata = {
  title: "내 프로필",
  description: "이력서를 올려 경력 · 학력 · 기술을 정리한 프로필을 만듭니다.",
  robots: { index: false },
};

/**
 * 이력서로 프로필을 만드는 페이지를 렌더합니다.
 * @returns {JSX.Element} 내 프로필 페이지
 */
export default function ProfilePage() {
  return (
    <main id="main" className="page-shell py-6">
      <h1 className="sr-only">내 프로필</h1>
      <ProfileUpload />
    </main>
  );
}
