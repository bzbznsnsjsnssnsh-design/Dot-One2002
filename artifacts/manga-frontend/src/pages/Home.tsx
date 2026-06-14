import { useState, useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  useValidateCookies,
  getValidateCookiesQueryKey,
  useSaveCookies,
  useDeleteCookies,
  useGetSources,
  getGetSourcesQueryKey,
  useGetVoices,
  useSearchManga,
  useGetMangaChapters,
  getGetMangaChaptersQueryKey,
  useGenerateVideo,
  useGetJobStatus,
  getGetJobStatusQueryKey,
} from "@workspace/api-client-react";
import {
  Cookie,
  Trash2,
  CheckCircle2,
  XCircle,
  Search,
  Mic2,
  Globe,
  BookOpen,
  Video,
  Download,
  Loader2,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
} from "lucide-react";

// ─── Cookie Panel ─────────────────────────────────────────────────────────────

function CookiesPanel() {
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const { data: validation, isLoading: validating } = useValidateCookies({
    query: { queryKey: getValidateCookiesQueryKey() },
  });
  const saveMut = useSaveCookies();
  const deleteMut = useDeleteCookies();

  const handleSave = () => {
    if (!text.trim()) return;
    saveMut.mutate(
      { data: { cookies: text } },
      {
        onSuccess: () => {
          qc.invalidateQueries({ queryKey: getValidateCookiesQueryKey() });
          setText("");
        },
      }
    );
  };

  const handleDelete = () => {
    deleteMut.mutate(undefined, {
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: getValidateCookiesQueryKey() });
      },
    });
  };

  const handleValidate = () => {
    qc.invalidateQueries({ queryKey: getValidateCookiesQueryKey() });
  };

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-4"
      data-testid="section-cookies"
    >
      <div className="flex items-center gap-2">
        <Cookie className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">إعداد Gemini Cookies</h2>
        {validating ? (
          <Loader2 className="w-4 h-4 animate-spin text-muted-foreground mr-auto" />
        ) : validation?.valid ? (
          <span className="mr-auto flex items-center gap-1 text-xs font-medium text-green-400">
            <CheckCircle2 className="w-4 h-4" /> نشط
          </span>
        ) : (
          <span className="mr-auto flex items-center gap-1 text-xs font-medium text-red-400">
            <XCircle className="w-4 h-4" /> غير صالح
          </span>
        )}
      </div>

      <textarea
        data-testid="input-cookies"
        className="w-full h-28 bg-background border border-input rounded-lg px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground resize-none font-mono focus:outline-none focus:ring-2 focus:ring-ring"
        placeholder="الصق الكوكيز هنا (Netscape format أو key=value)..."
        value={text}
        onChange={(e) => setText(e.target.value)}
        dir="ltr"
      />

      <div className="flex gap-2 flex-wrap">
        <button
          data-testid="button-save-cookies"
          onClick={handleSave}
          disabled={saveMut.isPending || !text.trim()}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:opacity-90 disabled:opacity-50 transition-opacity"
        >
          {saveMut.isPending && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
          حفظ الكوكيز
        </button>
        <button
          data-testid="button-delete-cookies"
          onClick={handleDelete}
          disabled={deleteMut.isPending}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-destructive text-destructive-foreground text-sm font-medium hover:opacity-90 disabled:opacity-50 transition-opacity"
        >
          <Trash2 className="w-3.5 h-3.5" />
          حذف الكوكيز
        </button>
        <button
          data-testid="button-validate-cookies"
          onClick={handleValidate}
          disabled={validating}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-secondary text-secondary-foreground text-sm font-medium hover:bg-accent transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${validating ? "animate-spin" : ""}`} />
          تحليل الكوكيز
        </button>
      </div>

      {saveMut.isError && (
        <p className="text-xs text-destructive">فشل حفظ الكوكيز. حاول مرة أخرى.</p>
      )}
      {validation?.message && !validating && (
        <p className={`text-xs ${validation.valid ? "text-green-400" : "text-muted-foreground"}`}>
          {validation.message}
        </p>
      )}
    </section>
  );
}

// ─── Source Selector ──────────────────────────────────────────────────────────

const SOURCE_NAMES = [
  "mangadex",
  "suwayomi",
  "mihon",
  "tachiyomiSY",
  "kotatsu",
  "komikku",
  "mangayomi",
  "neko",
  "extensions",
];

interface SourceSelectorProps {
  selected: string[];
  onChange: (sources: string[]) => void;
}

function SourceSelector({ selected, onChange }: SourceSelectorProps) {
  const { data: sources = [], isLoading } = useGetSources({
    query: { queryKey: getGetSourcesQueryKey() },
  });

  const toggle = (name: string) => {
    if (selected.includes(name)) {
      if (selected.length > 1) onChange(selected.filter((s) => s !== name));
    } else {
      onChange([...selected, name]);
    }
  };

  const onlineCount = sources.filter((s) => s.online).length;

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-4"
      data-testid="section-sources"
    >
      <div className="flex items-center gap-2">
        <Globe className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">اختر المصادر للبحث</h2>
        {!isLoading && (
          <span className="mr-auto text-xs text-muted-foreground">
            {onlineCount} من {sources.length} متصلة
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {SOURCE_NAMES.map((name) => {
          const sourceInfo = sources.find((s) => s.name === name);
          const isOnline = sourceInfo?.online ?? null;
          const label = sourceInfo?.label ?? name;
          const isSelected = selected.includes(name);
          const isDisabled = isOnline === false;

          return (
            <button
              key={name}
              data-testid={`toggle-source-${name}`}
              onClick={() => !isDisabled && toggle(name)}
              disabled={isDisabled}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border transition-all ${
                isSelected && !isDisabled
                  ? "bg-primary text-primary-foreground border-primary"
                  : "bg-secondary text-secondary-foreground border-border hover:bg-accent"
              } ${isDisabled ? "opacity-40 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  isOnline === null
                    ? "bg-muted-foreground"
                    : isOnline
                    ? "bg-green-400"
                    : "bg-red-400"
                }`}
              />
              {label}
            </button>
          );
        })}
      </div>

      {isLoading && (
        <p className="text-xs text-muted-foreground flex items-center gap-1">
          <Loader2 className="w-3.5 h-3.5 animate-spin" /> جارٍ التحقق من المصادر...
        </p>
      )}
    </section>
  );
}

// ─── Voice Selector ───────────────────────────────────────────────────────────

interface VoiceSelectorProps {
  value: string;
  onChange: (v: string) => void;
}

function VoiceSelector({ value, onChange }: VoiceSelectorProps) {
  const { data: voices = [] } = useGetVoices();

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-3"
      data-testid="section-voices"
    >
      <div className="flex items-center gap-2">
        <Mic2 className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">اختر الصوت العربي</h2>
      </div>
      <select
        data-testid="select-voice"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-background border border-input rounded-lg px-3 py-2 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
      >
        {voices.map((v) => (
          <option key={v.id} value={v.id}>
            {v.label} — {v.dialect} ({v.gender})
          </option>
        ))}
      </select>
    </section>
  );
}

// ─── Search Panel ─────────────────────────────────────────────────────────────

interface MangaResultItem {
  id: string;
  title: string;
  source: string;
  coverUrl?: string | null;
  type?: string | null;
}

interface SearchPanelProps {
  selectedSources: string[];
  onSelect: (item: MangaResultItem) => void;
  selectedId?: string;
}

function SearchPanel({ selectedSources, onSelect, selectedId }: SearchPanelProps) {
  const [query, setQuery] = useState("");
  const searchMut = useSearchManga();

  const handleSearch = () => {
    if (!query.trim()) return;
    searchMut.mutate({ data: { query: query.trim(), sources: selectedSources } });
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") handleSearch();
  };

  const results: MangaResultItem[] = (searchMut.data as MangaResultItem[] | undefined) ?? [];

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-4"
      data-testid="section-search"
    >
      <div className="flex items-center gap-2">
        <Search className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">ابحث عن عمل</h2>
      </div>

      <div className="flex gap-2">
        <input
          data-testid="input-search"
          type="text"
          className="flex-1 bg-background border border-input rounded-lg px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          placeholder="اسم المانجا أو المانهوا..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKey}
        />
        <button
          data-testid="button-search"
          onClick={handleSearch}
          disabled={searchMut.isPending || !query.trim()}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:opacity-90 disabled:opacity-50 transition-opacity"
        >
          {searchMut.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Search className="w-4 h-4" />
          )}
          بحث
        </button>
      </div>

      {searchMut.isError && (
        <p className="text-xs text-destructive">فشل البحث. تحقق من الاتصال.</p>
      )}

      {results.length > 0 && (
        <div className="space-y-2 max-h-80 overflow-y-auto scrollbar-thin">
          {results.map((item) => (
            <button
              key={`${item.source}-${item.id}`}
              data-testid={`card-manga-${item.id}`}
              onClick={() => onSelect(item)}
              className={`w-full flex items-center gap-3 p-3 rounded-lg border text-right transition-all hover:bg-accent ${
                selectedId === item.id
                  ? "border-primary bg-accent"
                  : "border-border bg-background"
              }`}
            >
              {item.coverUrl ? (
                <img
                  src={item.coverUrl}
                  alt={item.title}
                  className="w-10 h-14 object-cover rounded flex-shrink-0"
                  onError={(e) => {
                    (e.target as HTMLImageElement).style.display = "none";
                  }}
                />
              ) : (
                <div className="w-10 h-14 bg-muted rounded flex-shrink-0 flex items-center justify-center">
                  <BookOpen className="w-5 h-5 text-muted-foreground" />
                </div>
              )}
              <div className="flex-1 min-w-0 text-right">
                <p className="text-sm font-medium text-foreground truncate">{item.title}</p>
                <div className="flex items-center gap-1.5 mt-1 justify-end flex-wrap">
                  {item.type && (
                    <span className="text-xs px-2 py-0.5 rounded bg-muted text-muted-foreground">
                      {item.type}
                    </span>
                  )}
                  <span className="text-xs px-2 py-0.5 rounded bg-primary/20 text-primary font-medium">
                    {item.source}
                  </span>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}

      {searchMut.isSuccess && results.length === 0 && (
        <p className="text-xs text-muted-foreground text-center py-4">
          لا توجد نتائج. جرّب بحثاً آخر أو مصادر مختلفة.
        </p>
      )}
    </section>
  );
}

// ─── Chapter Selector ─────────────────────────────────────────────────────────

interface ChapterSelectorProps {
  manga: MangaResultItem;
  selectedChapterId: string;
  onSelect: (id: string, number: number) => void;
}

function ChapterSelector({ manga, selectedChapterId, onSelect }: ChapterSelectorProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  const { data: chapters = [], isLoading } = useGetMangaChapters(
    manga.source,
    manga.id,
    {
      query: {
        enabled: !!manga.id,
        queryKey: getGetMangaChaptersQueryKey(manga.source, manga.id),
      },
    }
  );

  const scrollBy = (dir: number) => {
    scrollRef.current?.scrollBy({ left: dir * 160, behavior: "smooth" });
  };

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-4"
      data-testid="section-chapters"
    >
      <div className="flex items-center gap-2">
        <BookOpen className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">
          اختر الفصل —{" "}
          <span className="text-primary">{manga.title}</span>
          <span className="text-xs text-muted-foreground mr-1">({manga.source})</span>
        </h2>
      </div>

      {isLoading ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="w-4 h-4 animate-spin" />
          تحميل الفصول...
        </div>
      ) : chapters.length === 0 ? (
        <p className="text-xs text-muted-foreground">لا توجد فصول متاحة.</p>
      ) : (
        <div className="relative">
          <button
            onClick={() => scrollBy(-1)}
            className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-card border border-border rounded-full p-1 hover:bg-accent transition-colors"
            data-testid="button-scroll-right"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <div
            ref={scrollRef}
            className="flex gap-2 overflow-x-auto scrollbar-thin mx-7 pb-1"
            dir="ltr"
          >
            {chapters.map((ch) => (
              <button
                key={ch.id}
                data-testid={`button-chapter-${ch.id}`}
                onClick={() => onSelect(ch.id, ch.number)}
                className={`flex-shrink-0 px-3 py-1.5 rounded-lg text-sm font-medium border transition-all ${
                  selectedChapterId === ch.id
                    ? "bg-primary text-primary-foreground border-primary"
                    : "bg-secondary text-secondary-foreground border-border hover:bg-accent"
                }`}
              >
                ف.{ch.number % 1 === 0 ? ch.number.toFixed(0) : ch.number}
              </button>
            ))}
          </div>
          <button
            onClick={() => scrollBy(1)}
            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-card border border-border rounded-full p-1 hover:bg-accent transition-colors"
            data-testid="button-scroll-left"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
        </div>
      )}
    </section>
  );
}

// ─── Generation Panel ─────────────────────────────────────────────────────────

const STEPS = [
  { key: "download", label: "تحميل الصفحات" },
  { key: "gemini", label: "تحليل Gemini AI" },
  { key: "tts", label: "توليد الصوت" },
  { key: "video", label: "بناء الفيديو" },
];

function stepIndex(progress: number): number {
  if (progress < 30) return 0;
  if (progress < 55) return 1;
  if (progress < 70) return 2;
  return 3;
}

interface GenerationPanelProps {
  manga: MangaResultItem | null;
  chapterId: string;
  voice: string;
}

function GenerationPanel({ manga, chapterId, voice }: GenerationPanelProps) {
  const [jobId, setJobId] = useState<string | null>(null);
  const genMut = useGenerateVideo();
  const qc = useQueryClient();

  const { data: jobStatus } = useGetJobStatus(jobId ?? "", {
    query: {
      enabled: !!jobId,
      queryKey: getGetJobStatusQueryKey(jobId ?? ""),
      refetchInterval: (query) => {
        const status = (query.state.data as { status?: string } | undefined)?.status;
        if (status === "done" || status === "error") return false;
        return 2000;
      },
    },
  });

  const handleGenerate = () => {
    if (!manga || !chapterId || !voice) return;
    genMut.mutate(
      {
        data: {
          mangaId: manga.id,
          chapterId,
          source: manga.source,
          voice,
          mangaTitle: manga.title,
        },
      },
      {
        onSuccess: (res) => {
          const r = res as { jobId: string };
          setJobId(r.jobId);
          qc.invalidateQueries({ queryKey: getGetJobStatusQueryKey(r.jobId) });
        },
      }
    );
  };

  const isRunning =
    jobStatus?.status === "processing" || jobStatus?.status === "pending";
  const isDone = jobStatus?.status === "done";
  const isError = jobStatus?.status === "error";
  const progress = jobStatus?.progress ?? 0;
  const currentStep = stepIndex(progress);
  const canGenerate = !!manga && !!chapterId;

  return (
    <section
      className="rounded-xl border border-border bg-card p-5 space-y-5"
      data-testid="section-generation"
    >
      <div className="flex items-center gap-2">
        <Video className="w-5 h-5 text-primary" />
        <h2 className="text-base font-semibold text-foreground">إنشاء ملخص فيديو</h2>
      </div>

      <button
        data-testid="button-generate"
        onClick={handleGenerate}
        disabled={!canGenerate || isRunning || genMut.isPending}
        className="w-full flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-primary text-primary-foreground text-base font-semibold hover:opacity-90 disabled:opacity-50 transition-opacity"
      >
        {(isRunning || genMut.isPending) ? (
          <Loader2 className="w-5 h-5 animate-spin" />
        ) : (
          <Video className="w-5 h-5" />
        )}
        إنشاء الفيديو
      </button>

      {!canGenerate && (
        <p className="text-xs text-muted-foreground text-center">
          اختر مانجا وفصلاً أولاً
        </p>
      )}

      {(isRunning || isDone || isError) && (
        <div className="space-y-4">
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>{jobStatus?.step ?? "جارٍ المعالجة..."}</span>
              <span>{progress}%</span>
            </div>
            <div className="h-2 rounded-full bg-muted overflow-hidden">
              <div
                className="h-full bg-primary rounded-full transition-all duration-500"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          <div className="space-y-2">
            {STEPS.map((step, i) => {
              const done = i < currentStep || isDone;
              const active = i === currentStep && isRunning;
              return (
                <div
                  key={step.key}
                  data-testid={`step-${step.key}`}
                  className={`flex items-center gap-3 text-sm ${
                    done ? "text-green-400" : active ? "text-foreground" : "text-muted-foreground"
                  }`}
                >
                  {done ? (
                    <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                  ) : active ? (
                    <Loader2 className="w-4 h-4 animate-spin flex-shrink-0" />
                  ) : (
                    <div className="w-4 h-4 rounded-full border border-muted-foreground flex-shrink-0" />
                  )}
                  {step.label}
                </div>
              );
            })}
          </div>

          {isError && (
            <p className="text-xs text-destructive bg-destructive/10 rounded-lg px-3 py-2">
              {jobStatus?.error ?? "حدث خطأ أثناء المعالجة"}
            </p>
          )}

          {isDone && jobId && (
            <a
              href={`/api/download/${jobId}`}
              download={`manga_summary_${jobId.slice(0, 8)}.mp4`}
              data-testid="link-download"
              className="flex items-center justify-center gap-2 w-full px-6 py-3 rounded-xl bg-green-600 text-white text-base font-semibold hover:bg-green-500 transition-colors"
            >
              <Download className="w-5 h-5" />
              تحميل الفيديو
            </a>
          )}
        </div>
      )}
    </section>
  );
}

// ─── Home Page ────────────────────────────────────────────────────────────────

export default function Home() {
  const [selectedSources, setSelectedSources] = useState<string[]>(SOURCE_NAMES);
  const [selectedVoice, setSelectedVoice] = useState("ar-SA-ZariyahNeural");
  const [selectedManga, setSelectedManga] = useState<MangaResultItem | null>(null);
  const [selectedChapterId, setSelectedChapterId] = useState("");

  const { data: voices = [] } = useGetVoices();
  useEffect(() => {
    if (voices.length > 0 && !selectedVoice) {
      setSelectedVoice(voices[0].id);
    }
  }, [voices]);

  return (
    <div className="min-h-screen bg-background" dir="rtl">
      <header className="border-b border-border bg-card/50 sticky top-0 z-40 backdrop-blur-sm">
        <div className="max-w-3xl mx-auto px-4 py-3 flex items-center gap-3">
          <Video className="w-6 h-6 text-primary" />
          <h1 className="text-lg font-bold text-foreground">منشئ ملخص المانجا بالفيديو</h1>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-6 space-y-4">
        <CookiesPanel />
        <SourceSelector selected={selectedSources} onChange={setSelectedSources} />
        <VoiceSelector value={selectedVoice} onChange={setSelectedVoice} />
        <SearchPanel
          selectedSources={selectedSources}
          onSelect={(item) => {
            setSelectedManga(item);
            setSelectedChapterId("");
          }}
          selectedId={selectedManga?.id}
        />
        {selectedManga && (
          <ChapterSelector
            manga={selectedManga}
            selectedChapterId={selectedChapterId}
            onSelect={(id) => setSelectedChapterId(id)}
          />
        )}
        <GenerationPanel
          manga={selectedManga}
          chapterId={selectedChapterId}
          voice={selectedVoice}
        />
      </main>
    </div>
  );
}
