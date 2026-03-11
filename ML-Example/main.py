import functions_framework
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
import json

# 訓練模型（每次 cold start 時訓練）
iris = load_iris()
model = RandomForestClassifier()
model.fit(iris.data, iris.target)

@functions_framework.http
def predict(request):
    request_json = request.get_json(silent=True)
    
    if not request_json or "features" not in request_json:
        return json.dumps({
            "error": "請提供 features，例如: {\"features\": [5.1, 3.5, 1.4, 0.2]}"
        }), 400

    features = request_json["features"]
    prediction = model.predict([features])[0]
    species = iris.target_names[prediction]

    return json.dumps({
        "prediction": int(prediction),
        "species": species
    })