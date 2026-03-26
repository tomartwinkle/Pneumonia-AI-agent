import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import cv2
import numpy as np
import tensorflow as tf
from agent.agent import agent_decision
from database.mysql_connect import insert_patient
from datetime import date

# Load model
model = tf.keras.models.load_model("model/pneumonia_model.h5")
classes = ["BACTERIA", "NORMAL", "VIRUS"]

# Grad-CAM setup
base_model = model.layers[0]

x = base_model.output
x = model.layers[1](x)
x = model.layers[2](x)
predictions = model.layers[3](x)

grad_model = tf.keras.models.Model(
    inputs=base_model.input,
    outputs=[base_model.get_layer("conv5_block16_concat").output, predictions]
)

def gradcam(img_array, class_index):
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)
        loss = predictions[:, class_index]

    grads = tape.gradient(loss, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0,1,2))

    conv_outputs = conv_outputs[0]
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)

    heatmap = np.maximum(heatmap, 0)
    heatmap /= np.max(heatmap)
    return heatmap


st.title("Pneumonia Detection AI Agent")

patient_id = st.text_input("Patient ID")
name = st.text_input("Patient Name")
age = st.number_input("Age", 0, 120)

uploaded_file = st.file_uploader("Upload Chest X-ray", type=["jpg","png","jpeg"])

if st.button("Predict"):
    if uploaded_file is not None:
        file_path = os.path.join("temp", uploaded_file.name)

        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        img = cv2.imread(file_path)
        img_resized = cv2.resize(img, (224,224))
        img_norm = img_resized / 255.0
        img_array = np.reshape(img_norm, (1,224,224,3))

        pred = model.predict(img_array)
        class_index = np.argmax(pred)
        confidence = np.max(pred)
        prediction = classes[class_index]

        # Grad-CAM
        heatmap = gradcam(img_array, class_index)
        heatmap = cv2.resize(heatmap, (224,224))
        heatmap = np.uint8(255 * heatmap)
        heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

        superimposed_img = heatmap * 0.4 + img_resized
        heatmap_path = os.path.join("temp", "heatmap.jpg")
        cv2.imwrite(heatmap_path, superimposed_img)

        # AI Agent decision
        severity, report = agent_decision(prediction, confidence)

        # Store in database
        data = (
            patient_id,
            name,
            age,
            date.today(),
            prediction,
            float(confidence),
            severity,
            report,
            file_path
        )
        insert_patient(data)

        # Show results
        st.image(file_path, caption="Uploaded X-ray")
        st.image(heatmap_path, caption="Grad-CAM Heatmap")

        st.write("Prediction:", prediction)
        st.write("Confidence:", confidence)
        st.write("Severity:", severity)
        st.write("Report:", report)