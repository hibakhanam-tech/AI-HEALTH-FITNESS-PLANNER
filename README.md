# AI Health & Fitness Planner Agent 🏋️‍♂️

The **AI Health & Fitness Planner** is a personalized health and fitness Agent powered by Agno AI Agent framework. This app generates tailored dietary and fitness plans based on user inputs such as age, weight, height, activity level, dietary preferences, and fitness goals.

## Features

- **Health Agent and Fitness Agent**
    - The app has two Agno agents that are specialists in giving Diet advice and Fitness/workout advice respectively.

- **Personalized Dietary Plans**:
  - Generates detailed meal plans (breakfast, lunch, dinner, and snacks).
  - Includes important considerations like hydration, electrolytes, and fiber intake.
  - Supports various dietary preferences like Keto, Vegetarian, Low Carb, etc.

- **Personalized Fitness Plans**:
  - Provides customized exercise routines based on fitness goals.
  - Covers warm-ups, main workouts, and cool-downs.
  - Includes actionable fitness tips and progress tracking advice.

- **Interactive Q&A**: Allows users to ask follow-up questions about their plans.


## Files

- `health_agent.py`: the whole app
- `requirements.txt`: the Python libraries it needs, with the versions it was tested with

## Before you start

Get a free Gemini API key from Google AI Studio: https://aistudio.google.com/apikey

Paste the key into the app's sidebar when it is running. Never put it in the code or on GitHub.

## Run it on your computer

Open a terminal in this folder, then run:

```bash
pip install -r requirements.txt
streamlit run health_agent.py
```

## Put it on Streamlit Community Cloud

1. Upload `health_agent.py`, `requirements.txt` and `README.md` to the top level of your GitHub repository, replacing the old files.
2. In Streamlit Community Cloud, set the main file to `health_agent.py`.
3. After changing `requirements.txt`, choose **Reboot app** from the app's menu.

The sidebar shows the app version, so you can check that the new files are live.

## If a plan does not appear

The app tries several Gemini models. If none of them works, it shows an error with technical details that name the cause.

## Credits

Based on the AI Health & Fitness Agent in [awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps).
