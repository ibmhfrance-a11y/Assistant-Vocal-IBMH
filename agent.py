# agent.py — cerveau de l'assistant
# Gère : connexion MCP, middleware, prompt dynamique, résumé auto

import asyncio
from typing import Callable

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_ollama import ChatOllama

from config import (
    OLLAMA_MODEL,
    OLLAMA_BASE_URL,
    MCP_SERVER_SCRIPT,
    SUMMARIZATION_TOKEN_TRIGGER,
    SUMMARIZATION_KEEP_MESSAGES,
    AssistantContext,
)
from memory import store, construire_contexte_long_terme


# ══════════════════════════════════════════════════════════════════
# MIDDLEWARE — system prompt dynamique
# ══════════════════════════════════════════════════════════════════

def creer_prompt_dynamique(user_id: str):
    """
    Retourne une fonction middleware qui adapte le system prompt
    selon l'état de la conversation et la mémoire long-terme.
    """
    def prompt_adaptatif(messages: list) -> str:
        nb_messages = len(messages)

        # Base du prompt — optimisé pour la voix
        base = (
            "Tu es un assistant vocal personnel, intelligent et bienveillant. "
            "Réponds toujours en français, avec des phrases courtes et naturelles, "
            "comme si tu parlais — évite les listes à puces, les titres en gras, "
            "et le markdown. Sois direct et chaleureux."
        )

        # Adapte la concision selon la longueur de la conversation
        if nb_messages > 20:
            base += (
                " La conversation est longue — sois particulièrement concis "
                "et va droit au but."
            )
        elif nb_messages > 10:
            base += " Reste concis et clair."

        # Injecte la mémoire long-terme si disponible
        contexte_memoire = construire_contexte_long_terme(user_id)
        if contexte_memoire:
            base += f"\n\nCe que tu sais de l'utilisateur :\n{contexte_memoire}"

        return base

    return prompt_adaptatif


# ══════════════════════════════════════════════════════════════════
# INTERCEPTEUR MCP — logging des appels d'outils
# ══════════════════════════════════════════════════════════════════

async def intercepteur_logging(request, handler):
    """
    Intercepteur simple : affiche les appels d'outils dans le terminal.
    Utile pour déboguer et comprendre ce que fait l'agent.
    """
    print(f"  [outil] → {request.name}({request.args})")
    result = await handler(request)
    print(f"  [outil] ← {request.name} OK")
    return result


# ══════════════════════════════════════════════════════════════════
# CLASSE PRINCIPALE
# ══════════════════════════════════════════════════════════════════

class AssistantAgent:
    """
    Encapsule l'agent LangChain + le client MCP.
    Gère le cycle de vie de la connexion et l'historique.
    """

    def __init__(self, user_id: str = "utilisateur_principal"):
        self.user_id = user_id
        self.context = AssistantContext(user_id=user_id)
        self.historique: list[dict] = []
        self.llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
        )
        self.client = None
        self.tools = []
        self._prompt_fn = creer_prompt_dynamique(user_id)

    async def initialiser(self):
        """Connecte le client MCP et charge les outils."""
        self.client = MultiServerMCPClient(
            {
                "assistant": {
                    "transport": "stdio",
                    "command": "./venv/bin/python3.12",
                    "args": [MCP_SERVER_SCRIPT],
                }
            },
            tool_interceptors=[intercepteur_logging],
        )
        self.tools = await self.client.get_tools()
        noms = [t.name for t in self.tools]
        print(f"Outils chargés : {noms}")

    def _construire_messages(self, question: str) -> list[dict]:
        """
        Construit la liste de messages à envoyer au LLM :
        system prompt dynamique + historique + nouvelle question.
        Applique une fenêtre glissante simple pour ne pas dépasser
        le contexte (garde les N derniers échanges).
        """
        FENETRE_MAX = SUMMARIZATION_KEEP_MESSAGES * 2  # messages (user+assistant)

        system_prompt = self._prompt_fn(self.historique)

        # Tronque l'historique si trop long
        historique_recent = self.historique[-FENETRE_MAX:]

        messages = [
            {"role": "system", "content": system_prompt},
            *historique_recent,
            {"role": "user", "content": question},
        ]
        return messages

    async def repondre(self, question: str) -> str:
        """
        Traite une question et retourne la réponse de l'agent.
        Met à jour l'historique automatiquement.
        """
        if not self.client:
            return "Erreur : l'agent n'est pas initialisé. Appelle `await agent.initialiser()` d'abord."

        messages = self._construire_messages(question)

        # Bind les outils au LLM
        llm_avec_outils = self.llm.bind_tools(self.tools)

        # Boucle ReAct simplifiée
        reponse_finale = await self._boucle_react(llm_avec_outils, messages)

        # Sauvegarde dans l'historique
        self.historique.append({"role": "user", "content": question})
        self.historique.append({"role": "assistant", "content": reponse_finale})

        return reponse_finale

    async def _boucle_react(self, llm, messages: list, max_iterations: int = 5) -> str:
        """
        Boucle ReAct : le LLM peut appeler des outils en plusieurs tours
        avant de donner sa réponse finale.
        """
        from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage, AIMessage
        import json

        # Convertit les dicts en objets LangChain
        lc_messages = []
        for m in messages:
            role = m["role"]
            content = m["content"]
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))

        # Crée un dict name→tool pour les appels
        tools_map = {t.name: t for t in self.tools}

        for _ in range(max_iterations):
            reponse = await llm.ainvoke(lc_messages)
            lc_messages.append(reponse)

            # Si pas d'appels d'outils → réponse finale
            if not reponse.tool_calls:
                return reponse.content

            # Exécute chaque outil demandé
            for appel in reponse.tool_calls:
                nom = appel["name"]
                args = appel["args"]
                tool_call_id = appel["id"]

                if nom in tools_map:
                    try:
                        resultat = await tools_map[nom].ainvoke(args)
                    except Exception as e:
                        resultat = f"Erreur lors de l'exécution de {nom} : {e}"
                else:
                    resultat = f"Outil '{nom}' non trouvé."

                lc_messages.append(
                    ToolMessage(content=str(resultat), tool_call_id=tool_call_id)
                )

        return "Je n'ai pas pu terminer la tâche dans le nombre d'étapes autorisées."

    async def repondre_stream(self, question: str):
        """
        Générateur asynchrone qui renvoie les mots (tokens) de la réponse finale
        au fur et à mesure de leur génération. Met à jour l'historique à la fin.
        """
        if not self.client:
            yield "Erreur : l'agent n'est pas initialisé."
            return

        messages = self._construire_messages(question)
        llm_avec_outils = self.llm.bind_tools(self.tools)

        reponse_finale_texte = ""
        async for chunk in self._boucle_react_stream(llm_avec_outils, messages):
            reponse_finale_texte += chunk
            yield chunk

        self.historique.append({"role": "user", "content": question})
        self.historique.append({"role": "assistant", "content": reponse_finale_texte})

    async def _boucle_react_stream(self, llm, messages: list, max_iterations: int = 5):
        from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage, AIMessage
        
        lc_messages = []
        for m in messages:
            role = m["role"]
            content = m["content"]
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))

        tools_map = {t.name: t for t in self.tools}

        for _ in range(max_iterations):
            reponse_complete = None
            is_tool_call = False
            
            async for chunk in llm.astream(lc_messages):
                if reponse_complete is None:
                    reponse_complete = chunk
                else:
                    reponse_complete += chunk
                
                if chunk.tool_call_chunks:
                    is_tool_call = True
                
                if chunk.content and not is_tool_call:
                    yield chunk.content

            lc_messages.append(reponse_complete)

            if not reponse_complete.tool_calls:
                return # Fin de la réponse

            # Exécution des outils
            for appel in reponse_complete.tool_calls:
                nom = appel["name"]
                args = appel["args"]
                tool_call_id = appel["id"]

                if nom in tools_map:
                    try:
                        resultat = await tools_map[nom].ainvoke(args)
                    except Exception as e:
                        resultat = f"Erreur lors de l'exécution de {nom} : {e}"
                else:
                    resultat = f"Outil '{nom}' non trouvé."

                lc_messages.append(ToolMessage(content=str(resultat), tool_call_id=tool_call_id))
                
        yield "\n(Interrompu : limite d'outils atteinte)"

    def reinitialiser_historique(self):
        """Efface l'historique de la conversation courante."""
        self.historique = []
        print("Historique effacé.")

    async def fermer(self):
        """Ferme proprement la connexion MCP."""
        if self.client:
            # Le client se ferme automatiquement, pas de méthode explicite
            self.client = None
