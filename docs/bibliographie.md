# 📚 Analyse Bibliographique

Cette section résume l'analyse des travaux de recherche (Annexe G) qui fondent l'approche technique de SmartLearn-Presence RAG.

## 1. Systèmes E-Learning & IA Avancée

**Future Internet (2024) : E-FedCloud**
- *Sujet* : Engagement et apprentissage fédéré.
- *Apport au projet* : Valide la pertinence de mesurer l'engagement en temps réel dans des environnements d'apprentissage.

**Kulkarni et al. (2024) : ACE**
- *Sujet* : Éducation cognitive basée sur l'IA.
- *Apport au projet* : Fournit un cadre de référence sur la façon dont l'IA peut s'adapter cognitivement au niveau d'attention des étudiants, justifiant notre "Score d'engagement" combinant présence, regard et expression.

## 2. Utilisation de RAG dans l'Éducation

**Insight-Ed (2024)**
- *Sujet* : Plateforme E-Learning avec RAG et EmotionLLM.
- *Apport au projet* : C'est l'inspiration principale de notre architecture. L'utilisation conjointe de l'analyse d'émotions (EmotionLLM) et d'un pipeline RAG pour générer des recommandations est prouvée efficace.

**ERIC (2024) & KA-RAG (2024)**
- *Sujet* : Agents RAG éducatifs et utilisation de Knowledge Graphs.
- *Apport au projet* : Confirme que l'approche Retrieval-Augmented Generation (RAG) est la méthode la plus fiable (moins d'hallucinations) pour fournir des recommandations pédagogiques aux enseignants.

## 3. Détection d'Émotions & Présence

**Dai & Sarukkai (2024) : Parrot**
- *Sujet* : Agent IA pour salle de classe.
- *Apport au projet* : Montre l'importance d'utiliser des modèles de vision par ordinateur rapides et précis (comme YOLO ou MTCNN couplés à InsightFace) pour ne pas perturber le déroulement du cours avec de la latence.

---
*Conclusion de l'analyse* : L'architecture combinant `InsightFace` (Vision), `EmotionLLM` (Engagement) et `LlamaIndex/ChromaDB` (RAG) est parfaitement alignée avec l'état de l'art scientifique de 2024/2025 pour les plateformes E-Learning intelligentes.
