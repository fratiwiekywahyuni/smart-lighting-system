import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def build_model():
    data = []

    for gerakan in [0, 1]:
        for cahaya in range(0, 4001, 100):
            if gerakan == 1 and cahaya < 2000:
                lampu = 1
            else:
                lampu = 0

            data.append([gerakan, cahaya, lampu])

    df = pd.DataFrame(
        data,
        columns=["gerakan", "cahaya", "lampu"]
    )

    df.to_csv("data.csv", index=False)

    X = df[["gerakan", "cahaya"]]
    y = df["lampu"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    model = DecisionTreeClassifier(
        max_depth=3,
        random_state=42
    )

    model.fit(X_train, y_train)

    prediksi = model.predict(X_test)
    akurasi = accuracy_score(y_test, prediksi)

    return model, akurasi