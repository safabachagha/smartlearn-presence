import { useEffect, useRef, useState } from "react";
import { Sparkles, Send, BookOpen, Info, Bot, User as UserIcon } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

const DEMO_RECOMMENDATIONS = [
  {
    id: 1,
    title: "Revoir les mécanismes d'attention (Transformers)",
    reason: "Votre engagement a baissé de 18% pendant la séance NLP du 12/06.",
    tag: "Natural Language Processing",
    relevance: 92,
  },
  {
    id: 2,
    title: "Exercices pratiques sur le fine-tuning de CNN",
    reason: "Score d'engagement stable mais résultats en dessous de la moyenne de classe.",
    tag: "XR / Vision",
    relevance: 81,
  },
  {
    id: 3,
    title: "Approfondir les pipelines RAG (chunking, embeddings)",
    reason: "Sujet directement lié à votre projet de fin d'année.",
    tag: "Recommandé pour votre PFA",
    relevance: 88,
  },
];

export default function RecommendationsPage() {
  const { token } = useAuth();
  const [recommendations, setRecommendations] = useState(null);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        // L'endpoint /recommendations étudiant n'existe pas encore —
        // on utilise les données de démo
        setRecommendations(DEMO_RECOMMENDATIONS);
        setIsDemo(true);
      } catch {
        setRecommendations(DEMO_RECOMMENDATIONS);
        setIsDemo(true);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <Layout title="Recommandations pédagogiques" breadcrumb="Recommandations IA">
      {isDemo && (
        <div className="flex items-start gap-2.5 rounded-lg bg-info-bg text-info-text px-4 py-3 text-[13px] mb-6">
          <Info size={16} className="mt-0.5 shrink-0" />
          <p>
            Suggestions de démonstration — générées ici en attendant que le pipeline RAG
            (<code>/recommendations</code>) soit branché côté backend.
          </p>
        </div>
      )}

      <div className="grid lg:grid-cols-[1fr_1.1fr] gap-6 items-start">
        <div className="space-y-4">
          <p className="flex items-center gap-2 text-[13px] font-bold text-muted">
            <Sparkles size={14} className="text-primary" /> Générées à partir de votre engagement récent
          </p>
          {recommendations?.map((r) => (
            <Card key={r.id} className="!shadow-card">
              <div className="flex items-start justify-between gap-3 mb-2">
                <h4 className="font-bold text-ink dark:text-white text-[14px] leading-snug">{r.title}</h4>
                <span className="shrink-0 rounded-full bg-primary-light text-primary text-[11px] font-extrabold px-2.5 py-1">
                  {r.relevance}%
                </span>
              </div>
              <p className="text-[13px] text-muted leading-relaxed">{r.reason}</p>
              <span className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-semibold text-muted">
                <BookOpen size={12} /> {r.tag}
              </span>
            </Card>
          ))}
        </div>

        <RagChat token={token} />
      </div>
    </Layout>
  );
}

function RagChat({ token }) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Posez-moi une question sur vos cours — je m'appuie sur le contenu de votre semestre pour vous répondre.",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async (e) => {
    e.preventDefault();
    const question = input.trim();
    if (!question || busy) return;
    setMessages((m) => [...m, { role: "user", text: question }]);
    setInput("");
    setBusy(true);
    try {
      const res = await api.ragAsk(question, token);
      setMessages((m) => [...m, { role: "assistant", text: res.answer }]);
    } catch {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          text: "Le service de recommandations (RAG) n'est pas encore branché côté backend — cette réponse est un aperçu de l'interface prévue à cet effet.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card
      title="Assistant pédagogique"
      icon={Bot}
      className="flex flex-col h-[420px] sm:h-[520px]"
      bodyClassName="flex-1 flex flex-col min-h-0"
    >
      <div className="flex-1 overflow-y-auto -mx-6 px-6 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-2.5 ${m.role === "user" ? "flex-row-reverse" : ""}`}>
            <span
              className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
                m.role === "user" ? "bg-ink dark:bg-white/20 text-white" : "bg-primary text-white"
              }`}
            >
              {m.role === "user" ? <UserIcon size={14} /> : <Bot size={14} />}
            </span>
            <p
              className={`max-w-[80%] rounded-xl px-3.5 py-2.5 text-[13px] leading-relaxed ${
                m.role === "user"
                  ? "bg-ink text-white dark:bg-white/10"
                  : "bg-sidebar dark:bg-white/5 text-body dark:text-white/85"
              }`}
            >
              {m.text}
            </p>
          </div>
        ))}
        {busy && (
          <div className="flex gap-2.5">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary text-white">
              <Bot size={14} />
            </span>
            <span className="flex items-center gap-1 rounded-xl bg-sidebar dark:bg-white/5 px-3.5 py-2.5">
              {[0, 1, 2].map((i) => (
                <span
                  key={i}
                  className="h-1.5 w-1.5 rounded-full bg-muted animate-bounce"
                  style={{ animationDelay: `${i * 0.12}s` }}
                />
              ))}
            </span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={send} className="mt-4 flex gap-2 pt-4 border-t border-line dark:border-darkline">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ex : Quels chapitres réviser avant l'examen de NLP ?"
          className="flex-1 rounded-lg border border-line dark:border-darkline bg-white dark:bg-darkbg px-3.5 py-2.5 text-[13px] focus:border-primary transition-colors"
        />
        <button
          type="submit"
          disabled={busy}
          className="flex items-center justify-center rounded-lg bg-primary px-4 text-white hover:bg-primary-dark transition-colors disabled:opacity-60"
          aria-label="Envoyer"
        >
          <Send size={16} />
        </button>
      </form>
    </Card>
  );
}
