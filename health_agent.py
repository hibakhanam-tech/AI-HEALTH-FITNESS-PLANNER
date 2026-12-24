import time

import streamlit as st
from agno.agent import Agent
from agno.run.agent import RunEvent
from agno.models.google import Gemini

APP_VERSION = "3.0"

# Tried in order: if one model is retired, overloaded, too slow or over its
# usage limit, the app moves on to the next one.
GEMINI_MODEL_IDS = [
    "gemini-flash-latest",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
]

# Without a limit, a stuck Gemini request would keep the page loading forever.
REQUEST_TIMEOUT_SECONDS = 60

# If models are overloaded, wait this long and then try those ones once more.
OVERLOAD_WAIT_SECONDS = 5

st.set_page_config(
    page_title="AI Health & Fitness Planner",
    page_icon="🏋️‍♂️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0fff4;
        border: 1px solid #9ae6b4;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fffaf0;
        border: 1px solid #fbd38d;
    }
    div[data-testid="stExpander"] div[role="button"] p {
        font-size: 1.1rem;
        font-weight: 600;
    }
    </style>
""", unsafe_allow_html=True)

class GeminiError(Exception):
    """Raised when no Gemini model could answer. Keeps the details of each attempt."""

    def __init__(self, attempts):
        self.attempts = attempts
        super().__init__(attempts[-1][1])

def build_model(model_id, api_key):
    return Gemini(
        id=model_id,
        api_key=api_key,
        client_params={"http_options": {"timeout": REQUEST_TIMEOUT_SECONDS * 1000}},
        # Less hidden "thinking" before writing, so the reply starts sooner.
        generation_config={"thinking_config": {"thinking_level": "low"}},
    )

def stream_reply(agent, prompt, title, live_text):
    """Run an agent, showing its text on the page as it is written, and return the text."""
    text = ""
    for event in agent.run(prompt, stream=True):
        # Agno reports a failed Gemini call as an event instead of raising.
        if event.event == RunEvent.run_error.value:
            raise RuntimeError(event.content or "The AI model returned an error.")
        if event.event == RunEvent.run_content.value and event.content:
            text += event.content
            live_text.markdown(f"### {title}\n\n{text}")
    if not text:
        raise RuntimeError("The AI model returned an empty response.")
    return text

def run_agent(api_key, prompt, title, **agent_settings):
    """Get a reply, trying each Gemini model in turn until one works."""
    # Start with the model that worked last time, if there is one.
    working = st.session_state.get("working_model")
    model_ids = sorted(GEMINI_MODEL_IDS, key=lambda model_id: model_id != working)

    attempts = []
    live_text = st.empty()
    for round_number in range(2):
        overloaded = []
        for model_id in model_ids:
            live_text.markdown(f"### {title}")
            try:
                agent = Agent(model=build_model(model_id, api_key), **agent_settings)
                text = stream_reply(agent, prompt, title, live_text)
                st.session_state.working_model = model_id
                return text
            except Exception as e:
                message = str(e)
                attempts.append((model_id, message))
                if is_key_problem(message):
                    raise GeminiError(attempts)  # Another model would fail in the same way.
                if "UNAVAILABLE" in message:
                    overloaded.append(model_id)
            finally:
                live_text.empty()
        if round_number == 1 or not overloaded:
            break
        live_text.info("Gemini is busy. Trying again in a few seconds...")
        time.sleep(OVERLOAD_WAIT_SECONDS)
        model_ids = overloaded
    live_text.empty()
    raise GeminiError(attempts)

def is_key_problem(message):
    return any(word in message for word in ("API key", "API_KEY", "PERMISSION_DENIED", "UNAUTHENTICATED"))

def show_error(error):
    message = str(error)
    lowered = message.lower()
    if is_key_problem(message):
        st.error("❌ Google did not accept this API key. Check that you copied all of it, or create a new one in Google AI Studio.")
    elif "timed out" in lowered or "timeout" in lowered or "deadline" in lowered:
        st.error("❌ Gemini took too long to reply. Please try again in a minute.")
    elif "RESOURCE_EXHAUSTED" in message:
        st.error("❌ Your Gemini API key has reached its usage limit. Wait a while, or check your quota in Google AI Studio.")
    elif "UNAVAILABLE" in message:
        st.error("❌ Gemini is overloaded right now. Please try again in a minute.")
    else:
        st.error("❌ Something went wrong. The technical details below show the cause.")

    with st.expander("Technical details", expanded=True):
        for model_id, detail in getattr(error, "attempts", [("App", message)]):
            st.markdown(f"**{model_id}**")
            st.code(detail, language=None)

def display_dietary_plan(plan_content):
    with st.expander("📋 Your Personalized Dietary Plan", expanded=True):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 🎯 Why this plan works")
            st.info(plan_content.get("why_this_plan_works", "Information not available"))
            st.markdown("### 🍽️ Meal Plan")
            st.write(plan_content.get("meal_plan", "Plan not available"))
        
        with col2:
            st.markdown("### ⚠️ Important Considerations")
            considerations = plan_content.get("important_considerations", "").split('\n')
            for consideration in considerations:
                if consideration.strip():
                    st.warning(consideration)

def display_fitness_plan(plan_content):
    with st.expander("💪 Your Personalized Fitness Plan", expanded=True):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 🎯 Goals")
            st.success(plan_content.get("goals", "Goals not specified"))
            st.markdown("### 🏋️‍♂️ Exercise Routine")
            st.write(plan_content.get("routine", "Routine not available"))
        
        with col2:
            st.markdown("### 💡 Pro Tips")
            tips = plan_content.get("tips", "").split('\n')
            for tip in tips:
                if tip.strip():
                    st.info(tip)

def main():
    if 'dietary_plan' not in st.session_state:
        st.session_state.dietary_plan = {}
        st.session_state.fitness_plan = {}
        st.session_state.qa_pairs = []
        st.session_state.plans_generated = False

    st.title("🏋️‍♂️ AI Health & Fitness Planner")
    st.markdown("""
        <div style='background-color: #00008B; padding: 1rem; border-radius: 0.5rem; margin-bottom: 2rem;'>
        Get personalized dietary and fitness plans tailored to your goals and preferences.
        Our AI-powered system considers your unique profile to create the perfect plan for you.
        </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.header("🔑 API Configuration")
        st.caption(f"App version {APP_VERSION}")
        gemini_api_key = st.text_input(
            "Gemini API Key",
            type="password",
            help="Enter your Gemini API key to access the service"
        ).strip()
        
        if not gemini_api_key:
            st.warning("⚠️ Please enter your Gemini API Key to proceed")
            st.markdown("[Get your API key here](https://aistudio.google.com/apikey)")
            return
        
        st.success("API Key entered")

    if gemini_api_key:
        st.header("👤 Your Profile")
        
        col1, col2 = st.columns(2)
        
        with col1:
            age = st.number_input("Age", min_value=10, max_value=100, step=1, help="Enter your age")
            height = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, step=0.1)
            activity_level = st.selectbox(
                "Activity Level",
                options=["Sedentary", "Lightly Active", "Moderately Active", "Very Active", "Extremely Active"],
                help="Choose your typical activity level"
            )
            dietary_preferences = st.selectbox(
                "Dietary Preferences",
                options=["Vegetarian", "Keto", "Gluten Free", "Low Carb", "Dairy Free"],
                help="Select your dietary preference"
            )

        with col2:
            weight = st.number_input("Weight (kg)", min_value=20.0, max_value=300.0, step=0.1)
            sex = st.selectbox("Sex", options=["Male", "Female", "Other"])
            fitness_goals = st.selectbox(
                "Fitness Goals",
                options=["Lose Weight", "Gain Muscle", "Endurance", "Stay Fit", "Strength Training"],
                help="What do you want to achieve?"
            )

        if st.button("🎯 Generate My Personalized Plan", use_container_width=True):
            st.session_state.plans_generated = False
            with st.spinner("Creating your perfect health and fitness routine..."):
                try:
                    user_profile = f"""
                    Age: {age}
                    Weight: {weight}kg
                    Height: {height}cm
                    Sex: {sex}
                    Activity Level: {activity_level}
                    Dietary Preferences: {dietary_preferences}
                    Fitness Goals: {fitness_goals}
                    """

                    meal_plan = run_agent(
                        gemini_api_key,
                        user_profile,
                        "🍽️ Writing your meal plan...",
                        name="Dietary Expert",
                        role="Provides personalized dietary recommendations",
                        instructions=[
                            "Consider the user's input, including dietary restrictions and preferences.",
                            "Suggest a detailed meal plan for the day, including breakfast, lunch, dinner, and snacks.",
                            "Provide a brief explanation of why the plan is suited to the user's goals.",
                            "Focus on clarity, coherence, and quality of the recommendations.",
                        ]
                    )
                    dietary_plan = {
                        "why_this_plan_works": "High Protein, Healthy Fats, Moderate Carbohydrates, and Caloric Balance",
                        "meal_plan": meal_plan,
                        "important_considerations": """
                        - Hydration: Drink plenty of water throughout the day
                        - Electrolytes: Monitor sodium, potassium, and magnesium levels
                        - Fiber: Ensure adequate intake through vegetables and fruits
                        - Listen to your body: Adjust portion sizes as needed
                        """
                    }

                    routine = run_agent(
                        gemini_api_key,
                        user_profile,
                        "🏋️‍♂️ Writing your exercise routine...",
                        name="Fitness Expert",
                        role="Provides personalized fitness recommendations",
                        instructions=[
                            "Provide exercises tailored to the user's goals.",
                            "Include warm-up, main workout, and cool-down exercises.",
                            "Explain the benefits of each recommended exercise.",
                            "Ensure the plan is actionable and detailed.",
                        ]
                    )
                    fitness_plan = {
                        "goals": "Build strength, improve endurance, and maintain overall fitness",
                        "routine": routine,
                        "tips": """
                        - Track your progress regularly
                        - Allow proper rest between workouts
                        - Focus on proper form
                        - Stay consistent with your routine
                        """
                    }

                    st.session_state.dietary_plan = dietary_plan
                    st.session_state.fitness_plan = fitness_plan
                    st.session_state.plans_generated = True
                    st.session_state.qa_pairs = []

                except Exception as e:
                    show_error(e)

        if st.session_state.plans_generated:
            display_dietary_plan(st.session_state.dietary_plan)
            display_fitness_plan(st.session_state.fitness_plan)

            st.header("❓ Questions about your plan?")
            question_input = st.text_input("What would you like to know?")

            if st.button("Get Answer"):
                if question_input:
                    with st.spinner("Finding the best answer for you..."):
                        dietary_plan = st.session_state.dietary_plan
                        fitness_plan = st.session_state.fitness_plan

                        context = f"Dietary Plan: {dietary_plan.get('meal_plan', '')}\n\nFitness Plan: {fitness_plan.get('routine', '')}"
                        full_context = f"{context}\nUser Question: {question_input}"

                        try:
                            answer = run_agent(gemini_api_key, full_context, "💬 Answering...", markdown=True)
                            st.session_state.qa_pairs.append((question_input, answer))
                        except Exception as e:
                            show_error(e)

            if st.session_state.qa_pairs:
                st.header("💬 Q&A History")
                for question, answer in st.session_state.qa_pairs:
                    st.markdown(f"**Q:** {question}")
                    st.markdown(f"**A:** {answer}")

if __name__ == "__main__":
    main()