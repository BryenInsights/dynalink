# DynaLink 🔗

**An interactive "Glass Box" for RAG, visualizing how AI understands and retrieves information from documents.**

Built during the **AI Tinkerers Hackathon @ Generation AI Paris 2025**.

## 🎬 Demo

![DynaLink Demo](assets/dynalink_demo.gif)

*Watch how DynaLink visualizes document chunks retrieval in real-time*

[📺 Watch the full demo on LinkedIn](https://www.linkedin.com/posts/bryen-param_aitinkerers-generationaiparis-hackathon-activity-7408135976792768513-YOE6)

## 💡 What It Does
*   **📄 PDF to Knowledge Graph**: Automatically dissects PDFs into chapters and concepts using Gemini, visualizing them as an interactive force-directed graph (D3.js).
*   **🧠 Visualized Thinking**: Watch the AI search in real-time! DynaLink animates the Hybrid Search process, showing how it combines **Semantic** (vector) and **Keyword** matching to find the best context.
*   **🎓 Educational Workbench**: Peels back the layers of RAG (Retrieval-Augmented Generation) with a dedicated "Learning Mode," helping developers and users understand exactly how their data is processed.

## 🛠️ Tech Stack
*   **Frontend**: React 18, TypeScript, Tailwind CSS
*   **Visualization**: D3.js (Force-directed graph simulations)
*   **AI & Models**: Google Gemini API (`gemini-3-flash-preview` for structure/reasoning, `text-embedding-004` for vectors)
*   **Processing**: `pdf.js` (Client-side extraction), Custom Hybrid Search Engine (Cosine Similarity + BM25)
*   **Database**: Neo4j (Optional graph persistence)

## 🚀 Why I Built This
RAG systems are often "black boxes", you put a document in and get an answer out, but you don't see *how* it happened. I built DynaLink to make the invisible visible, turning the abstract mathematics of vector embeddings into a tangible, interactive experience.

**Note:** Initial prototype built with Google AI Studio during the hackathon, then refined and debugged for production use.


---
🚀 [Live Demo](#) (Coming soon!)