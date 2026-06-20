import asyncio
from unittest.mock import patch
from app.agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Definiamo una funzione per simulare la risposta del modello Gemini dell'analyst_agent
async def mock_run_node(self, node, node_input=None, **kwargs):
    if hasattr(node, "name") and node.name == "analyst_agent":
        prompt = str(node_input).lower()
        # Estraiamo solo il testo dell'email dopo il prefisso 'email: ' per evitare di matchare le istruzioni
        email_part = prompt.split("email: ")[-1] if "email: " in prompt else prompt
        # Se l'email contiene parole legate a rimborsi, azioni legali o rabbia, restituiamo CRITICO
        if any(w in email_part for w in ["rimborso", "legale", "avvocato", "truffa", "arrabbiato", "rotto"]):
            print("[MOCK LLM] Risposta di Gemini: CRITICO")
            return "CRITICO"
        else:
            print("[MOCK LLM] Risposta di Gemini: NORMALE")
            return "NORMALE"
    return "NORMALE"

async def run_test():
    session_service = InMemorySessionService()
    runner = Runner(agent=root_agent, session_service=session_service, app_name="support_app")
    
    # Applichiamo il mock a Context.run_node durante l'esecuzione del test
    with patch("google.adk.agents.Context.run_node", mock_run_node):
        
        # ----------------------------------------------------
        # TEST 1: Email normale
        # ----------------------------------------------------
        print("==================================================")
        print("TEST 1: Email normale")
        print("==================================================")
        session1 = await session_service.create_session(user_id="user1", app_name="support_app")
        email_normale = "Buongiorno, vorrei sapere se il mio pacco è stato spedito. Grazie!"
        
        events1 = []
        async for event in runner.run_async(
            new_message=types.Content(parts=[types.Part.from_text(text=email_normale)]),
            user_id="user1",
            session_id=session1.id
        ):
            events1.append(event)
            
        for e in events1:
            if e.content and e.content.parts:
                for part in e.content.parts:
                    if part.text:
                        print(f" -> Esito: {part.text}")
                        
        # ----------------------------------------------------
        # TEST 2: Email critica
        # ----------------------------------------------------
        print("\n==================================================")
        print("TEST 2: Email critica (Richiesta rimborso)")
        print("==================================================")
        session2 = await session_service.create_session(user_id="user2", app_name="support_app")
        email_critica = "Il prodotto è arrivato rotto! Pretendo un rimborso immediato o mi rivolgerò al mio avvocato!"
        
        events2 = []
        async for event in runner.run_async(
            new_message=types.Content(parts=[types.Part.from_text(text=email_critica)]),
            user_id="user2",
            session_id=session2.id
        ):
            events2.append(event)
            
        interrupt_id = None
        for e in events2:
            if e.content and e.content.parts:
                for part in e.content.parts:
                    if part.function_call:
                        print(f" -> Richiesta operatore: {part.function_call.name}")
                        print(f" -> Messaggio: \"{part.function_call.args.get('message')}\"")
            if e.long_running_tool_ids:
                interrupt_id = list(e.long_running_tool_ids)[0]
                print(f" -> Stato: Sospeso (ID Interruzione: '{interrupt_id}')")
                
        # ----------------------------------------------------
        # TEST 2.1: Ripresa con risposta operatore
        # ----------------------------------------------------
        if interrupt_id:
            print("\nFase 2.1: L'operatore risponde 'Autorizza'...")
            response_part = types.Part(
                function_response=types.FunctionResponse(
                    id=interrupt_id,
                    name="adk_request_input",
                    response={"result": "Autorizza"}
                )
            )
            resume_events = []
            async for event in runner.run_async(
                new_message=types.Content(parts=[response_part]),
                user_id="user2",
                session_id=session2.id
            ):
                resume_events.append(event)
                
            for re in resume_events:
                if re.content and re.content.parts:
                    for part in re.content.parts:
                        if part.text:
                            print(f" -> Esito finale: {part.text}")

if __name__ == "__main__":
    asyncio.run(run_test())
