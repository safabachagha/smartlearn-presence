"""
Service de génération LLM — Module RAG SmartLearn-Presence.

Génère du contenu pédagogique (résumé, quiz QCM, recommandations) en combinant :
  - Les chunks retrouvés par RAGRetrievalService (contexte du cours + base pédagogique)
  - L'API Google Gemini 1.5 Flash (LLM exclusif du module RAG)

Contraintes RGPD :
  - Aucun nom ou donnée personnelle n'est envoyé au LLM externe.
  - Seuls les chunks de texte anonymisés et les métriques agrégées sont transmis.
"""

import os
import json
import logging
import re
from typing import Optional

import requests

from backend.rag.retrieval import RAGRetrievalService

logger = logging.getLogger(__name__)

# ─── Configuration LLM ────────────────────────────────────────────────────────

GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL    = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_API_URL  = f"https://generativelanguage.googleapis.com/v1/models/{GEMINI_MODEL}:generateContent"

LLM_TEMPERATURE = 0.3  # Réponses précises et répétables


# ─── Service de génération ────────────────────────────────────────────────────

class RAGGenerationService:
    """
    Service de génération de contenu pédagogique via RAG + Google Gemini.

    Prend un RAGRetrievalService en paramètre pour récupérer le contexte,
    puis appelle EXCLUSIVEMENT l'API Google Gemini 1.5 Flash pour générer le contenu.

    Méthodes :
      - generate_summary          : Résumé structuré en bullet points du cours
      - generate_quiz             : Quiz QCM (format JSON strict)
      - generate_recommendations  : Recommandations pédagogiques contextualisées
    """

    def __init__(self, retrieval_service: Optional[RAGRetrievalService] = None):
        self.retrieval = retrieval_service or RAGRetrievalService()
        logger.info("[Generation] Backend LLM : Google Gemini 1.5 Flash (Exclusif)")

    def _call_llm(self, prompt: str) -> str:
        """
        Envoie un prompt EXCLUSIVEMENT à l'API Google Gemini.
        Aucun fallback (pas d'Ollama, pas de règles statiques).
        """
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key or key in ("votre_cle_api_gemini_ici", "YOUR_GEMINI_API_KEY_HERE"):
            raise ValueError(
                "La variable GEMINI_API_KEY n'est pas configurée dans le fichier .env. "
                "Veuillez ajouter votre clé Google Gemini API pour utiliser le module RAG."
            )
        return self._call_gemini(prompt, key)

    def _call_gemini(self, prompt: str, api_key: str) -> str:
        """Appel direct et resilient a l'API Google Gemini avec retry (Scenario 3)."""
        import time
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": LLM_TEMPERATURE,
                "maxOutputTokens": 4096,
            },
        }
        params = {"key": api_key}
        max_retries = 3
        last_err = ""
        for attempt in range(1, max_retries + 1):
            try:
                resp = requests.post(GEMINI_API_URL, json=payload, params=params, timeout=35)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        return candidates[0]["content"]["parts"][0]["text"]
                last_err = f"HTTP {resp.status_code} : {resp.text[:200]}"
                logger.warning(f"[Generation] Tentative {attempt}/{max_retries} echouee ({last_err}). Reessai...")
                time.sleep(attempt * 2)
            except Exception as e:
                last_err = str(e)
                logger.warning(f"[Generation] Tentative {attempt}/{max_retries} echouee ({last_err}). Reessai...")
                time.sleep(attempt * 2)
        logger.error(f"[Generation] Echec definitif apres {max_retries} tentatives Gemini : {last_err}")
        raise RuntimeError(f"Service Gemini indisponible ou quota depasse ({last_err}).")

    # ── Generation du resume ──────────────────────────────────────────────────

    def generate_summary(self, session_id: str) -> str:
        """
        Génère un résumé structuré en bullet points des points essentiels du cours.

        Args:
            session_id : UUID de la séance

        Returns:
            Texte du résumé en markdown
        """
        logger.info(f"[Generation] Génération du résumé complet pour session={session_id}")

        chunks = self.retrieval.get_all_session_chunks(session_id=session_id)
        if not chunks:
            chunks = self.retrieval.query_session_content(
                session_id=session_id,
                query="Concepts principaux, définitions, idées clés et points essentiels du cours",
                top_k=20,
            )

        if not chunks:
            return (
                "Aucun contenu de cours n'a été trouvé pour cette séance. "
                "Veuillez d'abord ingérer le support de cours via /rag/ingest."
            )

        context = "\n\n---\n\n".join(c["text"] for c in chunks)

        prompt = f"""Tu es un professeur universitaire et expert en ingénierie pédagogique.
À partir de l'intégralité du contenu ci-dessous du support de cours, rédiges un résumé COMPLET, STRUCTURÉ et EXHAUSTIF qui couvre l'ENSEMBLE du document.

RÈGLE ABSOLUE ET STRICTE :
- Ne commence JAMAIS par une phrase de politesse ou d'introduction conversationnelle (ex: "Absolument !", "Bien sûr", "En tant que...", "Voici le résumé...").
- Commence DIRECTEMENT et IMMÉDIATEMENT par le premier titre : 📖 **1. VUE D'ENSEMBLE ET OBJECTIFS DU COURS**
- N'ajoute aucune conclusion conversationnelle à la fin.

LE RÉSUMÉ DOIT IMPÉRATIVEMENT RESPECTER CETTE STRUCTURE :

📖 **1. VUE D'ENSEMBLE ET OBJECTIFS DU COURS**
- Résumé synthétique du sujet global et des objectifs pédagogiques majeurs.

💡 **2. NOTIONS FONDAMENTALES ET DÉFINITIONS CLÉS**
- Présentation détaillée de tous les thèmes, définitions, formules et principes abordés dans le cours.
- Organisation en sous-points clairs et exhaustifs.

🎯 **3. SYNTHÈSE ET POINTS ESSENTIELS À RETENIR**
- Les éléments clés indispensables pour la révision et les examens.

CONSIGNES DE RÉDACTION :
- Couvre TOUS les chapitres/parties du document sans rien omettre.
- Rédige en français académique, clair, précis et professionnel.
- Termine OBLIGATOIREMENT toutes tes phrases proprement sans coupure.

CONTENU INTÉGRAL DU COURS :
{context}

RÉSUMÉ COMPLET DU COURS :"""

        return self._call_llm(prompt)

    # ── Génération du quiz QCM ────────────────────────────────────────────────

    def generate_quiz(self, session_id: str, num_questions: int = 10) -> list[dict]:
        """
        Génère un quiz QCM basé strictement sur le contenu du cours.

        Args:
            session_id     : UUID de la séance
            num_questions  : Nombre de questions (1-15)

        Returns:
            Liste de dicts {"question", "options", "correct_index", "explanation"}
            ou [{"raw_response": str}] en cas d'échec de parsing JSON
        """
        logger.info(f"[Generation] Génération quiz ({num_questions} questions) pour session={session_id}")

        chunks = self.retrieval.get_all_session_chunks(session_id=session_id)
        if not chunks:
            chunks = self.retrieval.query_session_content(
                session_id=session_id,
                query="Extraits importants, définitions, concepts clés pour créer des questions de compréhension",
                top_k=15,
            )

        if not chunks:
            return [{"raw_response": "Aucun contenu de cours trouvé. Veuillez d'abord ingérer le support de cours."}]

        context = "\n\n---\n\n".join(c["text"] for c in chunks)

        prompt = f"""Tu es un professeur expert en pédagogie. Crée exactement {num_questions} questions QCM \
à choix multiples (4 options, 1 seule correcte) basées STRICTEMENT sur le contenu du cours ci-dessous.
Les questions doivent varier et couvrir les différentes parties du cours pour tester la compréhension globale.
Toutes les questions et réponses doivent être en français.

IMPORTANT : Réponds UNIQUEMENT avec un tableau JSON valide, sans texte avant ni après.

Format JSON attendu :
[
  {{
    "question": "texte de la question",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_index": 2, // Variable aléatoirement entre 0, 1, 2 et 3
    "explanation": "Explication claire de pourquoi c'est la bonne réponse"
  }}
]

CONTENU DU COURS :
{context}

QUIZ JSON :"""

        raw = self._call_llm(prompt)
        return self._parse_quiz_json(raw)

    def _parse_quiz_json(self, raw_text: str) -> list[dict]:
        """
        Tente de parser la réponse JSON du quiz.
        Retourne le raw_text encapsulé si le parsing échoue.
        """
        # Extraire uniquement le JSON (supprimer les blocs markdown éventuels)
        cleaned = re.sub(r"```(?:json)?|```", "", raw_text).strip()

        # Chercher le premier '[' et le dernier ']'
        start = cleaned.find("[")
        end   = cleaned.rfind("]") + 1
        if start >= 0 and end > start:
            cleaned = cleaned[start:end]

        try:
            questions = json.loads(cleaned)
            # Validation basique de la structure
            import random
            validated = []
            for q in questions:
                if (
                    isinstance(q, dict)
                    and "question" in q
                    and "options" in q
                    and "correct_index" in q
                    and "explanation" in q
                    and len(q.get("options", [])) == 4
                    and isinstance(q["correct_index"], int)
                    and 0 <= q["correct_index"] <= 3
                ):
                    # Mélanger aléatoirement les options pour que la bonne réponse ne soit pas toujours la première
                    options = list(q["options"])
                    correct_opt = options[q["correct_index"]]
                    random.shuffle(options)
                    q["options"] = options
                    q["correct_index"] = options.index(correct_opt)
                    validated.append(q)
            if validated:
                return validated
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"[Generation] Échec parsing quiz JSON : {e}")

        # Fallback : retourner la réponse brute
        return [{"raw_response": raw_text}]

    # ── Génération des recommandations ────────────────────────────────────────

    def generate_recommendations(
        self,
        session_id: str,
        engagement_data: dict,
    ) -> dict:
        """
        Génère des recommandations pédagogiques contextualisées (dual-RAG).

        Args:
            session_id      : UUID de la séance
            engagement_data : {"presence": float, "score": float, "drop_periods": list[str]}

        Returns:
            {
              "recommendations": str,
              "sources_used":    list[str],
            }
        """
        logger.info(f"[Generation] Génération recommandations pour session={session_id}")

        presence      = engagement_data.get("presence", 0.0)
        score         = engagement_data.get("score", 0.0)
        drop_periods  = engagement_data.get("drop_periods", [])

        # Construire une requête contextuelle pour le retrieval
        retrieval_query = (
            f"Score d'engagement {score:.0f}% sur 100. "
            f"Taux de présence {presence:.0f}%. "
            f"Baisse d'attention détectée. Stratégies pédagogiques recommandées."
        )

        hybrid = self.retrieval.query_hybrid(
            session_id=session_id,
            query=retrieval_query,
            top_k_session=3,
            top_k_kb=2,
        )

        course_context      = hybrid["course_context"]
        pedagogical_context = hybrid["pedagogical_context"]
        kb_chunks           = hybrid["kb_chunks"]

        # Collecter les références bibliographiques
        sources_used = list({
            c["metadata"].get("source", "")
            for c in kb_chunks
            if c["metadata"].get("source", "")
        })

        drop_str = (
            ", ".join(drop_periods)
            if drop_periods
            else "Aucune période critique détectée"
        )

        course_ctx_block = (
            f"CONTENU DE LA SÉANCE :\n{course_context}\n\n"
            if course_context
            else ""
        )

        prompt = f"""Tu es un expert en ingénierie pédagogique universitaire. Tu rédiges des conseils courts, sérieux et immédiatement exploitables pour un professeur d'université.

DONNÉES DE LA SÉANCE EN COURS :
- Taux de présence visuelle : {presence:.1f}%
- Score d'engagement moyen : {score:.1f} / 100
- Périodes de baisse d'attention : {drop_str}

{course_ctx_block}INSPIRATION PÉDAGOGIQUE :
{pedagogical_context}

CONSIGNES STRICTES DE RÉDACTION :
1. TON ET STYLE PROFESSIONNEL :
   - Adresse-toi directement à l'enseignant de façon sobre, courtoise et professionnelle.
   - Ne fais AUCUN commentaire méta (ne parle JAMAIS de "SmartLearn", de "base de données", de "sources", de "ChromaDB", d' "algorithme" ou de "stratégie interne").
   - Ne cite AUCUNE source ni document bibliographique.

2. STRUCTURE CLAIRE ET CONCISE :
   - Commence par 1 phrase synthétique sur l'état général de la classe.
   - Propose exactement 3 recommandations pédagogiques concrètes et adaptées aux données.
   - Chaque recommandation doit comporter :
     • Un titre clair précédé d'un emoji pertinent (ex: 🎯, 💡, ⚡)
     • **Action :** La consigne pédagogique précise et concrète à appliquer.
     • **Objectif :** L'effet bénéfique attendu sur la concentration et la participation.

3. FINITION DU TEXTE :
   - Rédige des phrases complètes. Veille à ce que chaque phrase et chaque point soient entièrement terminés sans coupure.

RECOMMANDATIONS PÉDAGOGIQUES :"""

        recommendations_text = self._call_llm(prompt)

        return {
            "recommendations": recommendations_text,
            "sources_used":    sources_used,
        }

    def get_llm_info(self) -> dict:
        """Retourne des informations sur le backend LLM actif."""
        key = os.getenv("GEMINI_API_KEY", "").strip()
        ready = bool(key and key not in ("votre_cle_api_gemini_ici", "YOUR_GEMINI_API_KEY_HERE"))
        return {
            "backend":      "gemini",
            "model":        GEMINI_MODEL,
            "gemini_ready": ready,
        }
