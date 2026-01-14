
export interface RubricCriterion {
  id: string;
  name: string;
  maxPoints: number;
  description: string;
}

export interface TrainingMaterial {
  name: string;
  mimeType: string;
  data: string; // base64
}

export interface FileContent {
  name: string;
  mimeType: string;
  data: string; // base64
}

export interface SectionGrade {
  name: string;
  score: number;
  maxScore: number;
  comments: string;
  subsections?: SectionGrade[];
}

export interface GradingResult {
  totalScore: number;
  interviewScoreImpact: string;
  sections: SectionGrade[];
  overallSummary: string;
}
