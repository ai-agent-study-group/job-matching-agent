import { TriangleAlert } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";

const WARNING = "border-warning/40 bg-warning/10 text-warning";

/**
 * 목 데이터를 보여 주는 화면 위에 경고를 띄웁니다.
 * @returns {JSX.Element} 목 데이터 경고
 */
export const MockAlert = () => (
  <Alert className={`mb-6 ${WARNING}`}>
    <TriangleAlert aria-hidden />
    <AlertTitle>목 데이터</AlertTitle>
    <AlertDescription className="text-warning">
      매칭 API가 아직 없어 예시 데이터를 보여 줍니다. 실제 이력서 · 공고와
      관계없습니다.
    </AlertDescription>
  </Alert>
);

/**
 * 목 데이터 한 건 옆에 붙이는 표시를 보여 줍니다.
 * @returns {JSX.Element} 목 데이터 배지
 */
export const MockBadge = () => (
  <Badge variant="outline" className={WARNING}>
    목 데이터
  </Badge>
);

/** 목 데이터 카드 테두리. soft-card 위에 덧씀 */
export const MOCK_CARD = "border-2 border-dashed border-warning/40";
