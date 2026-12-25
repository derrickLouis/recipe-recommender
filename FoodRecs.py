import requests
import streamlit as st
import random
import os

st.set_page_config(
    page_title="Food Recs App",
    page_icon="🧊",
    layout="wide",)

try:
    app_id = os.environ["api_id"]  #Initialize secret api_id
    app_key = os.environ["api_key"] #Initialize secret api_key
except KeyError:
    st.error("Missing Edamam API credentials. Please set the api_id and api_key environment variables.")
    st.stop()

#Title Page
def title(): #First page user sees
    st.header("Welcome to Food Recs!")
    st.subheader("Enter your desired info to the left and watch the magic unfold.")
    st.image("Images/food.jpg", width = 200, caption="A spread of healthy, colorful food")
    st.write("This app will take your desired filters and give you the ingredients needed to make a recommended dish.")
    st.write("The app uses Edamam's Recipe API to give you only the best recommendations!")
    st.subheader("Enjoy!")
    st.write("---")
title()

@st.cache_data(ttl=600) #Avoid re-hitting the API on every widget interaction for the same filters
def fetchRecipes(url, params):
    r = requests.get(url, params=params, timeout=10) #Avoid hanging forever if the API doesn't respond
    r.raise_for_status()
    return r.json()

def recipeInfo(time=None, health=None, diet=None, minimum=None, maximum=None, aCount=10, randomOption=False):
    baseurl = "https://api.edamam.com/api/recipes/v2" #Api url
    params = {"type": "public", "app_id": app_id, "app_key": app_key}
    if health:
        params["health"] = health #Adds user chosen allergies to params; requests repeats the key per value
    if diet:
        params["diet"] = diet #Adds user chosen diet goals to params; requests repeats the key per value
    if time:
        params["mealType"] = time #Adds user chosen time of day
    if minimum <= maximum: #Ensures calorie choice is possible, adds calorie range to params
        params["calories"] = f"{minimum}-{maximum}"
        try:
            data = fetchRecipes(baseurl, params)
        except requests.exceptions.HTTPError as err:
            status = err.response.status_code if err.response is not None else None
            if status == 401:
                st.write("Aw man, those API credentials look invalid. Double-check the api_id and api_key environment variables.")
            elif status == 429:
                st.write("Aw man, we've hit the recipe service's rate limit. Please wait a bit and try again.")
            else:
                st.write("Aw man, the recipe service returned an error. Please try again in a moment.")
            return
        except requests.exceptions.RequestException:
            st.write("Aw man, we couldn't reach the recipe service right now. Please try again in a moment.")
            return
    else:
        st.write("Sorry! Your minimum can't be more than your max!")
        return

    #Print the Recipes
    try:
        recipeCount = data["count"]
        if recipeCount == 0:
            st.write("No recipes matched those filters. Try widening your calorie range or removing a health filter.")
            return
        if aCount <= recipeCount:
            iterations = aCount
        else:
            st.write("We don't have that many recipes! But here's what we do have.")
            iterations = recipeCount

        pageLimit = len(data['hits']) #Edamam only returns one page of hits even when count is higher
        if iterations > pageLimit:
            st.write(f"This result page only includes {pageLimit} of the {recipeCount} matching recipes, so that's all we can show right now.")
            iterations = pageLimit

        #Allows user to have completely unique responses; otherwise keeps the API's returned order
        indices = random.sample(range(len(data['hits'])), iterations) if randomOption else range(iterations)
        for num in indices:
            try: #Handles unexpected error
                label = data['hits'][num]['recipe']['label']
                st.subheader(f"{label}")
                st.image(data['hits'][num]['recipe']['image'], width=100, caption=label)
                for place,ingredient in enumerate(data['hits'][num]['recipe']['ingredientLines']):
                    st.write(f"{place + 1}. {ingredient}")
                st.write("---")
            except (KeyError, IndexError):
                continue
    except (KeyError, TypeError):
        st.write("Aw man there was an issue with your input...check again and everything will be fine.")

#SideBar - Allows user input
st.sidebar.title("Recipe Filters")

time = st.sidebar.radio("Select a Time of Day", ['Breakfast','Dinner','Lunch','Snack','Teatime'],index=None)
health = st.sidebar.multiselect(
    'Do you have any of these health concerns?',
    ['dairy-free', 'gluten-free', 'crustacean-free', 'kosher', 'peanut-free',
     'shellfish-free', 'tree-nut-free','vegan','vegetarian','low-sugar'])
diet = st.sidebar.multiselect(
    'Any dietary goals?',
    ['balanced', 'high-fiber', 'high-protein', 'low-carb', 'low-fat', 'low-sodium'])

minimum = st.sidebar.number_input("Enter a minimum calorie count",step=1,min_value=0,max_value=10000)
maximum = st.sidebar.number_input("Enter a maximum calorie count",step=1,min_value=0,max_value=10000,value=2000) #Default to a usable range instead of 0, so the first search isn't calories=0-0

minimum = int(abs(minimum // 1))
maximum = int(abs(maximum // 1))

randomOption = st.sidebar.toggle("Random Options")

aCount = st.sidebar.number_input(
    "How many results do you want?",
    step=1, min_value=1, max_value=100, value=10, #Avoid silently returning zero recipes
    help="Edamam only returns one page of matching recipes (up to 100), so asking for more than that won't get you more results.",
) #Capped to match what the API can actually return in a single page
recipeInfo(time,health,diet,minimum,maximum,aCount,randomOption)