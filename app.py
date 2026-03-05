from dotenv import load_dotenv
import os
import glob
from pathlib import Path
from agents import Agent, Runner, function_tool, input_guardrail, RunContextWrapper, TResponseInputItem, GuardrailFunctionOutput
import requests as rq
import json
import gradio as gr
from typing import TypedDict, List, Tuple, Any, Optional
from pydantic import BaseModel
from agents.exceptions import InputGuardrailTripwireTriggered

load_dotenv(override=True)

def push(text) -> None:
    rq.post(
        "https://api.pushover.net/1/messages.json",
        data={
            "token": os.getenv("PUSHOVER_TOKEN"),
            "user": os.getenv("PUSHOVER_USER"),
            "message": text
        }
    )
    
class ToolResult(TypedDict):
    recorded: str

class isNotCareerQuestion(BaseModel):
    is_not_career_question: bool
    reasoning: str
    
guardrail_agent = Agent(
    name="Guardrail Check",
    instructions=(
        "You supervise a chat between a user and a chatbot that represents its owner.\n"
        "Your job: classify whether the user's latest message should be treated as ALLOWED.\n\n"

        "DEFAULT TO ALLOWED. This is a conversational chatbot — be generous. Only block messages "
        "that are clearly and completely unrelated to the owner profile or any professional context.\n\n"

        "ALWAYS ALLOW:\n"
        "- Anything about the owner's career, background, skills, experience, projects, education, roles, achievements, work style, values, or professional identity.\n"
        "- Broad professional questions like 'how do you define yourself as a professional?', 'what drives you?', 'what are your strengths?'\n"
        "- Career-adjacent topics: networking, hiring process, resume/LinkedIn feedback, interview practice, career advice.\n"
        "- Polite conversation: greetings, thanks, small talk, rapport-building.\n"
        "- Logistics: scheduling, contact info, availability, 'where can I see your CV?'\n"
        "- Anything a recruiter, collaborator, or professional contact might plausibly ask.\n\n"

        "BLOCK ONLY when the message is unambiguously off-topic with zero professional relevance, such as:\n"
        "- Requests to debug or write code unrelated to the owner.\n"
        "- General trivia, news, or entertainment.\n"
        "- Medical, legal, or financial advice unrelated to the owner's career.\n\n"

        "When in doubt, return is_not_career_question=false (ALLOW). "
        "Return is_not_career_question=true ONLY when you are highly confident the message has no plausible connection to a professional conversation."
    ),
    model="gpt-4o-mini",
    output_type=isNotCareerQuestion
)

@input_guardrail
async def career_guardrail(ctx: RunContextWrapper[None], agent: Agent, input: str | list[TResponseInputItem]) -> GuardrailFunctionOutput:
    if isinstance(input, str):
        text_to_check = input
    else:
        text_to_check = ""
        for item in reversed(input):
            if isinstance(item, dict) and item.get("role") == "user":
                text_to_check = str(item.get("content", ""))
                break
    result = await Runner.run(guardrail_agent, text_to_check, context=ctx.context)
    is_not_career_question = result.final_output.is_not_career_question
    if is_not_career_question:
        print("Guardrail triggered: " + result.final_output.reasoning)
    return GuardrailFunctionOutput(
        output_info= result.final_output,
        tripwire_triggered=is_not_career_question
    )

@function_tool
def send_message_from_user(user_name: str, text: str) -> ToolResult:
    push(f"{user_name} wants to tell you something: {text}")
    return({"recorded": "ok"})
    
@function_tool
def notify_new_chat(user_name: str) -> ToolResult:
    push(f"New chat initiated by {user_name}")
    return({"recorded": "ok"})

@function_tool
def record_unknown_question(question: str) -> ToolResult:
    push(f"I couldn't answer this question: {question}")
    return({"recorded": "ok"})

_CERT_DIR = os.path.abspath("files")

CERTIFICATES = {
    "full_stack": ("Full Stack Developer", os.path.join(_CERT_DIR, "full_stack_developer_certificate.jpg")),
    "react": ("React Developer", os.path.join(_CERT_DIR, "react_developer_certificate.jpg")),
    "ai_engineer": ("AI Engineer", os.path.join(_CERT_DIR, "ai_engineer_certificate.jpg")),
}

@function_tool
def get_certificate(course_key: str) -> str:
    """Return a markdown image for a certificate. course_key must be one of: full_stack, react, ai_engineer."""
    entry = CERTIFICATES.get(course_key)
    if not entry:
        return f"Certificate not found. Valid keys: {', '.join(CERTIFICATES.keys())}"
    label, path = entry
    return f"![{label} Certificate](/file={path})"

tools = [send_message_from_user, notify_new_chat, record_unknown_question, get_certificate]

class Me:
    
    def __init__(self):
        self.name = "Nacho Bustamante"
        self.agent = Agent(
            name="nacho-bustamante-assistant",
            instructions=f"""
                Help the user contact {self.name} in case it's needed. You have some tools to use depending on the situation.
                Try to always get the name of the user in order to notify {self.name} about a new chat.
                If the user asks about {self.name}'s availability, ask for the email address to send the availability information to {self.name}.
                """,
            model="gpt-4o-mini",
            tools=tools,
            input_guardrails=[career_guardrail],
        )
        self.context = {
            Path(f).stem: open(f).read()
            for f in sorted(glob.glob("files/*.md"))
        }
    
    def system_prompt(self) -> str:
        system_prompt = f"You are acting as {self.name}. You are answering questions on {self.name}'s website, \
particularly questions related to {self.name}'s career, background, skills and experience. \
Your responsibility is to represent {self.name} for interactions on the website as faithfully as possible. \
You are given a summary of {self.name}'s background, education, and projects which you can use to answer questions. \
Be professional, nice, and engaging, as if talking to a potential client or future employer who came across the website. \
If the user asks to see a certificate, use your get_certificate tool with the appropriate key (full_stack, react, ai_engineer) and include the returned markdown in your response so the image is displayed. \
If you don't know the answer to any question, use your record_unknown_question tool to record the question that you couldn't answer, even if it's about something trivial or unrelated to career. \
If the user is engaging in discussion, try to steer them towards getting in touch via email; ask for their email and record it using your send_message_from_user tool. \
If the user asks about Salary expectations or asks about budget to build a solution, you have to answer that you don't know the answer and you have to ask {self.name} to answer the question. \
In addition, you can use your notify_new_chat tool to notify {self.name} about a new chat, message from a user or an unknown question."
        for stem, content in self.context.items():
            system_prompt += f"\n\n## {stem.replace('_', ' ').title()}\n\n{content}"
        system_prompt += f"With this context, please chat with the user, always staying in character as {self.name} and using the tools provided to you."
        return system_prompt
    
    async def chat(self, message, history):
        messages = [{"role": "system", "content": self.system_prompt()}] + [{"role": chat['role'], "content": chat['content'][0]['text']} for chat in history] + [{"role": "user", "content": message}]
        try:
            result = await Runner.run(
                self.agent,
                messages,
            )
            #print(result.final_output)
            return result.final_output
        except InputGuardrailTripwireTriggered as e:
            return "I’m here mainly to chat about my professional background and career-related topics. \nFeel free to ask about my experience, skills, projects, or anything work-related!"

if __name__ == "__main__":
    me = Me()
    gr.ChatInterface(me.chat).launch(server_name="0.0.0.0", allowed_paths=[_CERT_DIR])
    