/* プリセット種目ライブラリ */
const PARTS = ["胸", "背中", "脚", "肩", "腕", "体幹", "有酸素"];

const PRESET_EXERCISES = [
  // 胸
  { id: "bench_press", name: "ベンチプレス", part: "胸", compound: true, restSec: 150 },
  { id: "incline_db_press", name: "インクラインダンベルプレス", part: "胸", compound: true, restSec: 120 },
  { id: "chest_press_machine", name: "チェストプレスマシン", part: "胸", compound: true, restSec: 90 },
  { id: "dumbbell_fly", name: "ダンベルフライ", part: "胸", compound: false, restSec: 60 },
  { id: "cable_crossover", name: "ケーブルクロスオーバー", part: "胸", compound: false, restSec: 60 },
  { id: "dips", name: "ディップス", part: "胸", compound: true, restSec: 120 },
  { id: "pushup", name: "腕立て伏せ", part: "胸", compound: true, restSec: 60 },

  // 背中
  { id: "deadlift", name: "デッドリフト", part: "背中", compound: true, restSec: 180 },
  { id: "pullup", name: "懸垂", part: "背中", compound: true, restSec: 120 },
  { id: "lat_pulldown", name: "ラットプルダウン", part: "背中", compound: true, restSec: 90 },
  { id: "barbell_row", name: "バーベルロウ", part: "背中", compound: true, restSec: 120 },
  { id: "seated_row", name: "シーテッドロウ", part: "背中", compound: true, restSec: 90 },
  { id: "one_arm_db_row", name: "ワンハンドダンベルロウ", part: "背中", compound: false, restSec: 75 },

  // 脚
  { id: "squat", name: "スクワット", part: "脚", compound: true, restSec: 180 },
  { id: "leg_press", name: "レッグプレス", part: "脚", compound: true, restSec: 120 },
  { id: "leg_extension", name: "レッグエクステンション", part: "脚", compound: false, restSec: 60 },
  { id: "leg_curl", name: "レッグカール", part: "脚", compound: false, restSec: 60 },
  { id: "bulgarian_split_squat", name: "ブルガリアンスクワット", part: "脚", compound: true, restSec: 90 },
  { id: "calf_raise", name: "カーフレイズ", part: "脚", compound: false, restSec: 45 },
  { id: "hip_thrust", name: "ヒップスラスト", part: "脚", compound: true, restSec: 120 },

  // 肩
  { id: "overhead_press", name: "オーバーヘッドプレス", part: "肩", compound: true, restSec: 120 },
  { id: "db_shoulder_press", name: "ダンベルショルダープレス", part: "肩", compound: true, restSec: 90 },
  { id: "lateral_raise", name: "サイドレイズ", part: "肩", compound: false, restSec: 45 },
  { id: "rear_delt_fly", name: "リアデルトフライ", part: "肩", compound: false, restSec: 45 },
  { id: "face_pull", name: "フェイスプル", part: "肩", compound: false, restSec: 45 },

  // 腕
  { id: "barbell_curl", name: "バーベルカール", part: "腕", compound: false, restSec: 60 },
  { id: "dumbbell_curl", name: "ダンベルカール", part: "腕", compound: false, restSec: 60 },
  { id: "hammer_curl", name: "ハンマーカール", part: "腕", compound: false, restSec: 60 },
  { id: "tricep_pushdown", name: "トライセプスプレスダウン", part: "腕", compound: false, restSec: 60 },
  { id: "skull_crusher", name: "スカルクラッシャー", part: "腕", compound: false, restSec: 60 },

  // 体幹
  { id: "plank", name: "プランク", part: "体幹", compound: false, restSec: 45 },
  { id: "hanging_leg_raise", name: "ハンギングレッグレイズ", part: "体幹", compound: false, restSec: 60 },
  { id: "cable_crunch", name: "ケーブルクランチ", part: "体幹", compound: false, restSec: 45 },
  { id: "ab_wheel", name: "アブローラー", part: "体幹", compound: false, restSec: 60 },

  // 有酸素
  { id: "treadmill", name: "トレッドミル", part: "有酸素", compound: false, restSec: 0 },
  { id: "rowing_machine", name: "ローイングマシン", part: "有酸素", compound: false, restSec: 0 },
  { id: "bike", name: "エアロバイク", part: "有酸素", compound: false, restSec: 0 },
];

/* テンプレート（部位ベースの分割） */
const WORKOUT_TEMPLATES = [
  { id: "push", name: "プッシュ (胸・肩・腕)", parts: ["胸", "肩", "腕"], icon: "💪" },
  { id: "pull", name: "プル (背中・腕)", parts: ["背中", "腕"], icon: "🔙" },
  { id: "legs", name: "レッグデー", parts: ["脚"], icon: "🦵" },
  { id: "upper", name: "上半身", parts: ["胸", "背中", "肩", "腕"], icon: "🫁" },
  { id: "fullbody", name: "フルボディ", parts: ["胸", "背中", "脚", "肩"], icon: "🔥" },
  { id: "core_cardio", name: "体幹・有酸素", parts: ["体幹", "有酸素"], icon: "⏱️" },
];
