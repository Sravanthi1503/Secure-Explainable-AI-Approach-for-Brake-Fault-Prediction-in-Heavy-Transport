from django.shortcuts import render,redirect
from mainapp.models import *
from userapp.models import Feedback,Dataset
from adminapp.models import *
from django.contrib import messages
import time
from django.core.paginator import Paginator
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from django.core.files.storage import default_storage
from django.conf import settings
import numpy as np

# Create your views here.
import numpy as np
import os




def userdashboard(req):
    images_count =  User.objects.all().count()
    print(images_count)
    user_id = req.session["User_id"]
    user = User.objects.get(User_id = user_id)
    return render(req,'user/user-dashboard.html', {'detect' : images_count, 'la' : user})
  

def profile(req):
    user_id = req.session["User_id"]
    user = User.objects.get(User_id = user_id)
    if req.method == 'POST':
        user_name = req.POST.get('userName')
        user_age = req.POST.get('userAge')
        user_phone = req.POST.get('userPhNum')
        user_email = req.POST.get('userEmail')
        user_address = req.POST.get("userAddress")
        # user_img = request.POST.get("userimg")

        user.Full_name = user_name
        user.Age = user_age
        user.Address = user_address
        user.Phone_Number = user_phone
        user.Email=user_email
       

        if len(req.FILES) != 0:
            image = req.FILES['profilepic']
            user.Image = image
            user.Full_name = user_name
            user.Age = user_age
            user.Address = user_address
            user.Phone_Number = user_phone
            user.Email=user_email
            user.Address=user_address
            
            user.save()
            messages.success(req, 'Updated SUccessfully...!')
        else:
            user.Full_name = user_name
            user.Age = user_age
            user.save()
            messages.success(req, 'Updated SUccessfully...!')
            
    context = {"i":user}
    return render(req, 'user/user-profile.html', context)

def userlogout(req):
    user_id = req.session["User_id"]
    user = User.objects.get(User_id = user_id) 
    t = time.localtime()
    user.Last_Login_Time = t
    current_time = time.strftime('%H:%M:%S', t)
    user.Last_Login_Time = current_time
    current_date = time.strftime('%Y-%m-%d')
    user.Last_Login_Date = current_date
    user.save()
    messages.info(req, 'You are logged out..')
    return redirect('login')
from tensorflow.keras.models import load_model
from tensorflow.keras.optimizers import Adam

def userfeedbacks(req):
    id=req.session["User_id"]
    uusser=User.objects.get(User_id=id)
    if req.method == "POST":
        rating=req.POST.get("rating")
        review=req.POST.get("review")
        if not rating:
            messages.info(req,'give rating')
            return redirect('userfeedbacks')
        sid=SentimentIntensityAnalyzer()
        score=sid.polarity_scores(review)
        sentiment=None
        if score['compound']>0 and score['compound']<=0.5:
            sentiment='positive'
        elif score['compound']>=0.5:
            sentiment='very positive'
        elif score['compound']<-0.5:
            sentiment='very negative'
        elif score['compound']<0 and score['compound']>=-0.5:
            sentiment='negative'
        else :
            sentiment='neutral'
        # print(sentiment)        
        # print(rating,feed)
        Feedback.objects.create(Rating=rating, Review=review, Sentiment=sentiment, Reviewer=uusser)
        messages.success(req,'Feedback recorded')
        return redirect('userfeedbacks')
    return render(req,'user/user-feedbacks.html')



from django.shortcuts import render
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, fbeta_score
from sklearn.preprocessing import StandardScaler
import shap
import lime
from lime import lime_tabular

from django.shortcuts import render
import joblib  # Import joblib to load the model
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, fbeta_score
import shap
import lime
from lime import lime_tabular
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import pickle

def user_Gradiant_Boost(request):
    if request.method == 'POST':
        # Load and preprocess the datasets
        train_df = pd.read_csv('filtered_aps_failure_training_set.csv', na_values=["na"])
        test_df = pd.read_csv('filtered_aps_failure_test_set.csv', na_values=["na"])

        # Standardize column names and preprocess data
        train_df.columns = train_df.columns.str.strip()
        test_df.columns = test_df.columns.str.strip()
        df = pd.concat([train_df, test_df], ignore_index=True)
        df['class'] = df['class'].apply(lambda x: 1 if x == 'pos' else 0)
        df = df.apply(pd.to_numeric, errors='coerce').fillna(df.mean())

        # Separate features and target
        X = df.drop(columns=['class'])
        y = df['class']
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        # Get user input values
        user_input = {
            'aa_000': int(request.POST.get('aa_000', 0)),
            'ag_002': int(request.POST.get('ag_002', 0)),
            'ai_000': int(request.POST.get('ai_000', 0)),
            'am_000': int(request.POST.get('am_000', 0)),
            'bj_000': int(request.POST.get('bj_000', 0)),
            'cc_000': int(request.POST.get('cc_000', 0))   
            
        }
        # Create a DataFrame with all features initialized to zero
        input_data = pd.DataFrame(0, index=[0], columns=X.columns)

        # Update only the relevant features with user input values
        for feature, value in user_input.items():
            if feature in input_data.columns:
                input_data[feature] = value

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        input_data_scaled = scaler.transform(input_data)

        # Load model
        with open('gradient_boostinggg_model.pkl', 'rb') as f:
            gb_model = pickle.load(f)

        # Model evaluation
        y_pred = gb_model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred) * 100
        precision = precision_score(y_test, y_pred) * 100
        recall = recall_score(y_test, y_pred) * 100
        f2 = fbeta_score(y_test, y_pred, beta=2) * 100

        # SHAP explanation for the user input
        explainer = shap.Explainer(gb_model, X_train_scaled)
        shap_values = explainer(input_data_scaled)

        # Get top features that influence the prediction for this input
        top_features = pd.DataFrame(list(zip(X.columns, abs(shap_values.values[0]))),
                                    columns=['feature', 'importance']).nlargest(5, 'importance')

        # Solutions dictionary
        solutions = {
            'aa_000': "Check brake cylinder for air pressure issues.",
            'cc_000': "Inspect control valves for leakage.",
            'am_000': "Verify actuator motor for functionality.",
            'ag_002': "Check brake pads for wear.",
            'bj_000': "Inspect wheel hub assembly for alignment.",
            'ai_000': "Check ABS system for functionality.",
            'bt_000': "Inspect air hoses for leaks or blockages.",
            'ci_000': "Verify pressure sensors and wiring integrity.",
            'ck_000': "Check clutch mechanism and pressure system.",
            'al_000': "Inspect braking system for wear and alignment.",
            'aq_000': "Check actuator system for irregular behavior.",
            'ap_000': "Ensure hydraulic systems are leak-free.",
            'bh_000': "Inspect battery connections and charge levels.",
            'ag_001': "Check brake pads for wear and replace if necessary.",
            'bg_000': "Ensure gear engagement system is functioning properly.",
            'cn_001': "Check electronic control unit (ECU) connections.",
            'ag_003': "Inspect brake fluid and hydraulic line pressure.",
            'ba_003': "Verify electrical wiring for wear and short circuits.",
            'cn_000': "Inspect and clean air filters in the control system.",
            'cs_004': "Check for any malfunction in the signal processing system."
        }

        # Filter solutions for only the top relevant features
        likely_faulty_features = {feature: solutions[feature] for feature in top_features['feature'] if feature in solutions}

        # Pass data to the template
        data = {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f2_score": f2,
            "likely_faulty_features": likely_faulty_features
        }

        return render(request, 'user/Gboost_prediction.html', data)

    return render(request, 'user/Gboost_prediction.html')















    
    