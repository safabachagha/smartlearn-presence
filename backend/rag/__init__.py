"""
Module RAG — Package backend/rag/

Ce package implémente le pipeline RAG (Retrieval-Augmented Generation) du système
SmartLearn-Presence. Il couvre :
  - L'ingestion des supports de cours (PDF, PPTX, DOCX) dans ChromaDB (collection session_contents)
  - La base de connaissances pédagogiques (knowledge_base_50_entries.json → collection knowledge_base)
  - La génération de résumés, quiz QCM et recommandations pédagogiques via Gemini (avec fallback Ollama)
"""
