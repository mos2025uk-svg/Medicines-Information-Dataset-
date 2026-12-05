#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCF Canada - Expression orale - transparent scoring model for January 2027.

Run:  python3 -I prediction_model.py
Writes next to this file:
    prediction_output.md   (ranked tables, sensitivity checks, full ranking)
    prediction_scores.csv  (every item, every feature, every scenario rank)

Only the Python standard library is used, and the random seed is fixed,
so every run gives the same numbers.

DATA PROVENANCE
---------------
Every observation below was transcribed by hand from the research notes in
this folder (tache2_subjects.md, tache3_subjects.md, community_and_januaries.md,
user_sources_and_set_recycling.md, format_and_rotation.md). Those notes were
built from web-search extracts of unofficial prep sites; no page was read in
full and France Education international publishes no subjects.

Rules applied while transcribing:
  * One observation = (month reported, site that reported it).
  * Window for counting months: 2024-01 .. 2026-12.  Older sightings
    (2022-2023) are mentioned in comments only.
  * Trainer-written material (atvgroup-tcf.com) and pages labelled
    "prediction" (passtcf.net) are EXCLUDED from observations.
  * "Decembre 2026" items come from one page (formation-tcfcanada) whose
    month label may be an update date; they are kept but flagged in the report.
  * FlexiLingo counts ("reported by N sources") are copied where the notes
    captured them; 0 means "not captured", not "never reported".
  * Set membership follows user_sources_and_set_recycling.md:
      MAY26 = OPAL May-2026 set (+ Reussir May-2026 list), reported again
              Jul/Aug 2026 and, per the user's reading of OPAL, Dec 2026.
      JUN26 = June 2026 items (OPAL June text not indexed: proxy = other sites).
      SEP26 = September 2026 items.
      FEB26 = February 2026 items (weak "about 11-month echo" hypothesis).
"""

import csv
import math
import os
import random
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261205
N_SIM = 5000
TOP_K = 15
HALF_LIFE = 3.0          # months, recency decay
TARGET = "2027-01"
WINDOW = ("2024-01", "2026-12")
JANUARIES = ("2024-01", "2025-01", "2026-01")
FL_MAX = 9.0             # highest FlexiLingo count seen in the notes

# Strength of each recycled-set hypothesis (ordered as in the notes:
# May 2026 strongest, then June, September, February).
SET_STRENGTH = {"MAY26": 0.80, "JUN26": 0.45, "SEP26": 0.35, "FEB26": 0.20}

FEATURES = ("M", "R", "SET", "SRC", "FL", "JAN")
BASE_W = {"M": 0.25, "R": 0.25, "SET": 0.25, "SRC": 0.10, "FL": 0.10, "JAN": 0.05}

SCENARIOS = {
    "BASE":          dict(w=BASE_W, hl=HALF_LIFE),
    "S1_recence":    dict(w={"M": .15, "R": .45, "SET": .20, "SRC": .05, "FL": .10, "JAN": .05}, hl=HALF_LIFE),
    "S2_long_terme": dict(w={"M": .40, "R": .15, "SET": .05, "SRC": .15, "FL": .20, "JAN": .05}, hl=HALF_LIFE),
    "S3_sans_sets":  dict(w={"M": .25/.75, "R": .25/.75, "SET": 0.0, "SRC": .10/.75, "FL": .10/.75, "JAN": .05/.75}, hl=HALF_LIFE),
    "S4_egal":       dict(w={k: 1/6 for k in FEATURES}, hl=HALF_LIFE),
    "S5_janvier":    dict(w={"M": .25, "R": .20, "SET": .15, "SRC": .075, "FL": .075, "JAN": .25}, hl=HALF_LIFE),
    "S6_sets_fort":  dict(w={"M": .15, "R": .25, "SET": .45, "SRC": .05, "FL": .05, "JAN": .05}, hl=HALF_LIFE),
    "HL2":           dict(w=BASE_W, hl=2.0),
    "HL6":           dict(w=BASE_W, hl=6.0),
}

# ---------------------------------------------------------------------------
# DATA - TACHE 2 (interaction role-plays)
# gran: Q = one specific scenario, F = family of close variants
# ---------------------------------------------------------------------------
T2 = [
    dict(id="T2-01", gran="F", fl=8, sets=["MAY26"],
         fr="Agence de voyages / voyages organisés (préparer un voyage)",
         fa="آژانس مسافرتی / سفرهای سازمان‌یافته",
         obs=[("2024-01", "reussir"), ("2024-11", "reussir"), ("2025-07", "prepmontcfca"),
              ("2025-09", "reussir"), ("2026-05", "opal"), ("2026-07", "opal"), ("2026-08", "opal"),
              ("2026-11", "reussir"), ("2026-11", "opal"), ("2026-11", "tcfcad"),
              ("2026-12", "formation-tcfcanada")]),
    dict(id="T2-02", gran="Q", fl=0, sets=["MAY26", "SEP26"],
         fr="Fête de l'école (parent d'élève)",
         fa="جشن مدرسه (پرسش از یک والد دیگر)",
         obs=[("2026-04", "go-tcfcanada"), ("2026-05", "opal"), ("2026-09", "tcfcad"),
              ("2026-09", "go-tcfcanada"), ("2026-12", "formation-tcfcanada")]),
    dict(id="T2-03", gran="Q", fl=0, sets=["SEP26"],
         fr="Colocation / chambre à louer (questions au colocataire ou au propriétaire)",
         fa="هم‌خانگی / اتاق اجاره‌ای",
         obs=[("2025-09", "opal"), ("2026-01", "tcf-canada.ca"), ("2026-01", "prepmontcfca"),
              ("2026-03", "prepmontcfca"), ("2026-07", "reussir"), ("2026-09", "tcfcad"),
              ("2026-10", "reussir")]),   # + Aug 2023 (preptcfcanada)
    dict(id="T2-04", gran="F", fl=7, sets=[],
         fr="Louer un appartement (agent immobilier / propriétaire / ami en grande ville)",
         fa="اجارهٔ آپارتمان (بنگاه، مالک یا دوستی در شهر بزرگ)",
         obs=[("2024-01", "reussir"), ("2025-02", "reussir"), ("2025-12", "prepmontcfca"),
              ("2026-04", "prepmontcfca"), ("2026-10", "tcfcad"), ("2026-12", "formation-tcfcanada")]),
    dict(id="T2-05", gran="F", fl=8, sets=[],
         fr="Vélo à Ottawa (pistes cyclables, location, équipement) / location de vélo",
         fa="دوچرخه‌سواری در اتاوا / اجارهٔ دوچرخه",
         obs=[("2024-05", "reussir"), ("2024-11", "reussir"), ("2025-04", "reussir"),
              ("2025-07", "reussir"), ("2025-11", "reussir"), ("2025-12", "formation-tcfcanada"),
              ("2026-10", "opal")]),
    dict(id="T2-06", gran="F", fl=0, sets=["MAY26"],
         fr="Club sportif / salle de sport / club de randonnée (inscription)",
         fa="باشگاه ورزشی / کوهپیمایی (ثبت‌نام)",
         obs=[("2024-01", "prepmontcfca"), ("2025-03", "prepmontcfca"), ("2025-04", "prepmontcfca"),
              ("2025-05", "reussir"), ("2025-08", "tcf-canada.ca"), ("2026-05", "opal"),
              ("2026-12", "formation-tcfcanada")]),
    dict(id="T2-07", gran="Q", fl=7, sets=[],
         fr="Maison de vacances à louer (bord de mer / été)",
         fa="اجارهٔ خانهٔ تعطیلات کنار دریا",
         obs=[("2025-01", "prepmontcfca"), ("2025-01", "reussir"), ("2025-05", "reussir"),
              ("2025-08", "reussir"), ("2025-11", "prepmontcfca"), ("2025-12", "prepmontcfca"),
              ("2026-07", "prepmontcfca")]),
    dict(id="T2-08", gran="F", fl=0, sets=["FEB26", "SEP26"],
         fr="Accueil / installation dans une ville (un ami vous accueille ; vivre à Ottawa)",
         fa="استقرار در شهر جدید با کمک یک دوست",
         obs=[("2024-01", "prepmontcfca"), ("2025-03", "prepmontcfca"), ("2025-07", "prepmontcfca"),
              ("2026-02", "formation-tcfcanada"), ("2026-03", "go-tcfcanada"), ("2026-09", "go-tcfcanada")]),
    dict(id="T2-09", gran="F", fl=7, sets=["FEB26"],
         fr="Transports en commun (ville d'un ami, Montréal, nouvel arrivant)",
         fa="حمل‌ونقل عمومی شهر",
         obs=[("2025-03", "tcf-canada.ca"), ("2025-10", "reussir"), ("2025-10", "tcf-canada.ca"),
              ("2025-10", "go-tcfcanada"), ("2025-12", "prepmontcfca"), ("2025-12", "reussirmontest"),
              ("2026-02", "prepmontcfca")]),
    dict(id="T2-10", gran="Q", fl=0, sets=[],
         fr="Nouvel emploi / premier jour (ami, Toronto, entreprise canadienne)",
         fa="شغل جدید / نخستین روز کار دوست",
         obs=[("2025-01", "prepmontcfca"), ("2025-02", "reussir"), ("2025-09", "tcf-canada.ca"),
              ("2025-11", "opal"), ("2025-12", "formation-tcfcanada"), ("2026-01", "opal")]),
    dict(id="T2-11", gran="F", fl=0, sets=["JUN26"],
         fr="Restaurant : fête d'anniversaire / dîner entre collègues",
         fa="رستوران برای جشن تولد / شام همکاران",
         obs=[("2024-01", "opal"), ("2024-05", "go-tcfcanada"), ("2026-04", "go-tcfcanada"),
              ("2026-06", "kruremi"), ("2026-10", "reussir")]),   # + Feb 2023
    dict(id="T2-12", gran="F", fl=0, sets=[],
         fr="Vente d'affaires (avant un départ à l'étranger ; vélo, meubles, instrument, voiture)",
         fa="فروش وسایل (پیش از مهاجرت؛ دوچرخه، مبل، ساز)",
         obs=[("2025-03", "prepmontcfca"), ("2025-07", "go-tcfcanada"), ("2025-09", "opal"),
              ("2026-03", "reussir"), ("2026-10", "reussir"), ("2026-10", "tcfcad"),
              ("2026-11", "reussir")]),   # + Aug 2023
    dict(id="T2-13", gran="F", fl=0, sets=["FEB26"],
         fr="Vie de quartier / commerces pour un nouvel arrivant",
         fa="محله و فروشگاه‌ها برای تازه‌وارد",
         obs=[("2024-05", "reussir"), ("2025-04", "reussir"), ("2025-07", "reussir"),
              ("2025-12", "prepmontcfca"), ("2026-02", "reussir"), ("2026-11", "reussir"),
              ("2026-11", "opal"), ("2026-11", "world-today-news")]),
    dict(id="T2-14", gran="Q", fl=0, sets=["MAY26"],
         fr="Rendre visite à un ami au Canada en décembre (climat, bagages, activités d'hiver)",
         fa="دیدار از دوستی در کانادا در ماه دسامبر",
         obs=[("2025-01", "reussir"), ("2026-03", "tcfcad"), ("2026-05", "reussir"),
              ("2026-11", "tcfca")]),
    dict(id="T2-15", gran="F", fl=0, sets=["MAY26"],
         fr="Voyage / vacances au Canada ou au Québec (ami ou collègue de retour, conseils)",
         fa="سفر یا تعطیلات در کانادا/کبک (مشورت با دوست)",
         obs=[("2024-05", "reussir"), ("2025-01", "go-tcfcanada"), ("2025-11", "go-tcfcanada"),
              ("2026-05", "opal"), ("2026-11", "tcfcad")]),
    dict(id="T2-16", gran="F", fl=0, sets=[],
         fr="Week-end / séjour d'un ami (de retour d'un week-end ou d'un séjour sportif)",
         fa="آخر هفته یا سفر کوتاه دوست",
         obs=[("2024-10", "reussir"), ("2025-05", "reussir"), ("2025-08", "formation-tcfcanada"),
              ("2026-08", "tcfcad"), ("2026-11", "world-today-news"), ("2026-11", "go-tcfcanada")]),
    dict(id="T2-17", gran="Q", fl=0, sets=["MAY26"],
         fr="Garde d'enfant / baby-sitting (enfant d'un ami ou d'un voisin)",
         fa="نگهداری از کودک دوست یا همسایه",
         obs=[("2025-02", "reussir"), ("2025-04", "tcf-canada.ca"), ("2025-09", "tcf-canada.net"),
              ("2026-05", "opal"), ("2026-11", "opal"), ("2026-11", "go-tcfcanada")]),  # + Feb 2023
    dict(id="T2-18", gran="F", fl=0, sets=["FEB26"],
         fr="Cours de loisir (dessin, guitare, photo, pâtisserie, danse, jardinage, cuisine)",
         fa="کلاس‌های تفریحی (گیتار، عکاسی، رقص، آشپزی…)",
         obs=[("2024-01", "tcf-canada.ca"), ("2025-01", "tcf-canada.ca"), ("2025-11", "reussir"),
              ("2025-11", "formation-tcfcanada"), ("2025-12", "tcf-canada.ca"), ("2025-12", "prepmontcfca"),
              ("2025-12", "reussir"), ("2026-01", "formationtcfcanada"), ("2026-02", "prepmontcfca"),
              ("2026-08", "tcfcad"), ("2026-08", "reussir"), ("2026-11", "reussir")]),
    dict(id="T2-19", gran="F", fl=0, sets=[],
         fr="Invitation à une fête par un ami (heure, cadeau, tenue)",
         fa="دعوت دوست به مهمانی (ساعت، هدیه، لباس)",
         obs=[("2025-01", "prepmontcfca"), ("2025-05", "reussir"), ("2025-08", "prepmontcfca"),
              ("2025-10", "reussir"), ("2026-04", "tcfcad"), ("2026-10", "go-tcfcanada")]),
    dict(id="T2-20", gran="Q", fl=0, sets=["FEB26"],
         fr="Mariage (d'un ami, d'un collègue, du fils d'un ami)",
         fa="عروسی دوست یا همکار",
         obs=[("2025-01", "reussir"), ("2026-01", "reussir"), ("2026-01", "prepmontcfca"),
              ("2026-01", "tcf-canada.ca"), ("2026-02", "go-tcfcanada")]),
    dict(id="T2-21", gran="Q", fl=7, sets=["FEB26"],
         fr="Garder l'animal d'un voisin / d'un ami en voyage",
         fa="نگهداری از حیوان خانگی همسایه",
         obs=[("2025-09", "prepmontcfca"), ("2026-01", "prepmontcfca"), ("2026-01", "go-tcfcanada"),
              ("2026-02", "go-tcfcanada"), ("2026-02", "reussir")]),
    dict(id="T2-22", gran="Q", fl=8, sets=[],
         fr="Surveiller le logement d'un ami / d'un voisin absent",
         fa="مراقبت از خانهٔ دوست یا همسایه در غیابش",
         obs=[("2024-12", "go-tcfcanada"), ("2025-11", "cenacle360")]),
    dict(id="T2-23", gran="Q", fl=8, sets=[],
         fr="Location de voiture (agence)",
         fa="اجارهٔ خودرو",
         obs=[("2025-04", "reussir"), ("2026-01", "prepmontcfca"), ("2026-10", "tcfcad")]),
    dict(id="T2-24", gran="F", fl=7, sets=["FEB26"],
         fr="Musée / zoo / office de tourisme (parc de loisirs)",
         fa="موزه، باغ‌وحش، دفتر گردشگری",
         obs=[("2025-05", "reussir"), ("2025-08", "go-tcfcanada"), ("2026-02", "formation-tcfcanada"),
              ("2026-11", "world-today-news")]),
    dict(id="T2-25", gran="F", fl=0, sets=["JUN26"],
         fr="Activités municipales / centre culturel / ludothèque / clubs pour nouveaux arrivants",
         fa="فعالیت‌های شهرداری، مرکز فرهنگی، اسباب‌بازی‌خانه",
         obs=[("2024-01", "prepmontcfca"), ("2025-01", "prepmontcfca"), ("2025-04", "prepmontcfca"),
              ("2026-06", "go-tcfcanada"), ("2026-06", "kruremi"), ("2026-12", "formation-tcfcanada")]),
    dict(id="T2-26", gran="F", fl=0, sets=[],
         fr="Professeur de français / cours ou école de langues",
         fa="معلم فرانسه / آموزشگاه زبان",
         obs=[("2025-03", "reussir"), ("2025-04", "tcf-canada.ca"), ("2025-07", "prepmontcfca"),
              ("2026-01", "tcf-canada.ca")]),
    dict(id="T2-27", gran="F", fl=0, sets=[],
         fr="École des enfants (choisir une école, activité après l'école)",
         fa="مدرسهٔ فرزندان (انتخاب مدرسه، فعالیت بعد از مدرسه)",
         obs=[("2025-07", "reussir"), ("2026-04", "prepmontcfca"), ("2026-07", "reussir")]),
    dict(id="T2-28", gran="F", fl=0, sets=[],
         fr="Spectacle (touriste, sortie avec une collègue, article)",
         fa="نمایش و اجرای زنده",
         obs=[("2025-09", "go-tcfcanada"), ("2026-03", "reussir"), ("2026-08", "go-tcfcanada"),
              ("2026-10", "tcfcad")]),
    dict(id="T2-29", gran="F", fl=0, sets=[],
         fr="Film / cinéma / émission de télévision",
         fa="فیلم و سینما",
         obs=[("2024-07", "preptcfcanada"), ("2026-04", "prepmontcfca"), ("2026-04", "reussir"),
              ("2026-07", "reussir"), ("2026-11", "reussir")]),
    dict(id="T2-30", gran="F", fl=0, sets=[],
         fr="Déménagement (aide, objets lourds, camion, cartons)",
         fa="اسباب‌کشی (کمک، جابه‌جایی وسایل سنگین)",
         obs=[("2025-01", "prepmontcfca"), ("2025-10", "reussir"), ("2026-10", "reussir"),
              ("2026-11", "reussir"), ("2026-11", "tcfcad")]),
    dict(id="T2-31", gran="F", fl=0, sets=[],
         fr="Nouveau voisin dans l'immeuble / règlement de l'immeuble",
         fa="همسایهٔ جدید در ساختمان / مقررات ساختمان",
         obs=[("2024-10", "reussir"), ("2024-11", "tcfcanada-preparation"), ("2026-01", "prepmontcfca"),
              ("2026-11", "go-tcfcanada"), ("2026-11", "tcfcad")]),
    dict(id="T2-32", gran="Q", fl=0, sets=[],
         fr="Colis / livraison / envoi",
         fa="ارسال بسته / خدمات تحویل",
         obs=[("2025-11", "tcf-canada.ca"), ("2026-03", "go-tcfcanada"), ("2026-10", "go-tcfcanada")]),
    dict(id="T2-33", gran="Q", fl=0, sets=["JUN26"],
         fr="Vacances au bord de la mer (un ami en revient)",
         fa="تعطیلات کنار دریا (دوستی که برگشته)",
         obs=[("2025-03", "tcfcanada-preparation"), ("2025-12", "tcf-canada.ca"),
              ("2025-12", "prepmontcfca"), ("2026-06", "go-tcfcanada")]),
    dict(id="T2-34", gran="Q", fl=0, sets=["MAY26"],
         fr="Bibliothèque (accueil, inscription, conditions de prêt)",
         fa="کتابخانه (ثبت‌نام، شرایط امانت)",
         obs=[("2024-01", "tcf-canada.net"), ("2026-05", "opal"), ("2026-07", "opal"),
              ("2026-08", "opal")]),
    dict(id="T2-35", gran="Q", fl=0, sets=[],
         fr="Adoption d'un animal (animalerie / refuge)",
         fa="پذیرش حیوان خانگی",
         obs=[("2024-01", "go-tcfcanada"), ("2024-07", "preptcfcanada"), ("2026-11", "go-tcfcanada")]),
    dict(id="T2-36", gran="Q", fl=0, sets=["SEP26"],
         fr="Soins de santé / système de santé (ami francophone)",
         fa="نظام سلامت و درمان",
         obs=[("2026-09", "go-tcfcanada"), ("2026-11", "go-tcfcanada")]),
    dict(id="T2-37", gran="Q", fl=0, sets=[],
         fr="Organisation d'un repas / rencontre entre voisins",
         fa="برگزاری مهمانی یا دورهمی همسایه‌ها",
         obs=[("2026-08", "reussir"), ("2026-11", "reussir"), ("2026-11", "tcfcad")]),
    dict(id="T2-38", gran="Q", fl=0, sets=[],
         fr="Organisation de l'entreprise (équipes, horaires, pause déjeuner)",
         fa="سازمان شرکت (تیم‌ها، ساعت کار)",
         obs=[("2025-12", "prepmontcfca"), ("2026-11", "reussir")]),
    dict(id="T2-39", gran="Q", fl=0, sets=["SEP26"],
         fr="Restaurants / plats végétariens",
         fa="رستوران‌های گیاه‌خواری",
         obs=[("2026-04", "tcfcad"), ("2026-09", "tcfcad")]),
    dict(id="T2-40", gran="Q", fl=0, sets=["MAY26"],
         fr="Pourquoi j'adore le Canada (cuisine, habitants, paysages)",
         fa="چرا عاشق کانادا هستم",
         obs=[("2026-05", "opal")]),
    dict(id="T2-41", gran="Q", fl=0, sets=["MAY26"],
         fr="Aller chercher les parents d'un collègue à l'aéroport",
         fa="آوردن والدین همکار از فرودگاه",
         obs=[("2026-05", "reussir")]),
    dict(id="T2-42", gran="F", fl=0, sets=[],
         fr="Bénévolat / association (repas aux sans-abri, aide aux animaux)",
         fa="کار داوطلبانه / انجمن",
         obs=[("2025-11", "opal"), ("2026-04", "reussir")]),
    dict(id="T2-43", gran="Q", fl=0, sets=[],
         fr="Piscine municipale",
         fa="استخر شهرداری",
         obs=[("2024-07", "preptcfcanada"), ("2025-11", "reussir")]),
    dict(id="T2-44", gran="Q", fl=0, sets=[],
         fr="Ami canadien pas vu depuis longtemps (vie quotidienne)",
         fa="دوست کانادایی که مدت‌ها ندیده‌اید",
         obs=[("2026-10", "reussir")]),
    dict(id="T2-45", gran="Q", fl=0, sets=[],
         fr="Bien-être au travail (séances de yoga d'un collègue)",
         fa="یوگا در محل کار",
         obs=[("2026-10", "tcfcad")]),
    dict(id="T2-46", gran="Q", fl=0, sets=[],
         fr="Fête de promotion d'un collègue",
         fa="جشن ارتقای همکار",
         obs=[("2025-12", "reussir")]),
    dict(id="T2-47", gran="Q", fl=0, sets=[],
         fr="Une voisine invite votre enfant en vacances",
         fa="همسایه فرزندتان را به سفر دعوت می‌کند",
         obs=[("2026-11", "reussir")]),
    dict(id="T2-48", gran="Q", fl=0, sets=[],
         fr="Service de cuisine à domicile",
         fa="سرویس آشپزی در منزل",
         obs=[("2026-07", "go-tcfcanada")]),
    dict(id="T2-49", gran="Q", fl=0, sets=[],
         fr="Collègue qui change de service",
         fa="همکاری که بخشش را عوض می‌کند",
         obs=[("2026-03", "prepmontcfca")]),
    dict(id="T2-50", gran="Q", fl=0, sets=[],
         fr="Fête du Nouvel An au Canada",
         fa="جشن سال نو در کانادا",
         obs=[("2026-04", "prepmontcfca")]),
    dict(id="T2-51", gran="Q", fl=0, sets=[],
         fr="Stage de formation au Canada",
         fa="دورهٔ کارآموزی در کانادا",
         obs=[("2025-02", "reussir")]),
    dict(id="T2-52", gran="Q", fl=0, sets=[],
         fr="Offre d'emploi dans un restaurant",
         fa="آگهی استخدام در رستوران",
         obs=[("2026-04", "tcfcad")]),
    dict(id="T2-53", gran="Q", fl=0, sets=[],
         fr="Conseils avant un entretien d'embauche",
         fa="مشورت پیش از مصاحبهٔ کاری",
         obs=[("2025-09", "go-tcfcanada")]),
    dict(id="T2-54", gran="Q", fl=0, sets=[],
         fr="Voiture en panne au Canada",
         fa="خرابی خودرو",
         obs=[("2025-02", "reussir")]),
]

# ---------------------------------------------------------------------------
# DATA - TACHE 3 (point de vue)
# ---------------------------------------------------------------------------
T3 = [
    dict(id="T3-01", gran="Q", fl=0, sets=["SEP26"],
         fr="Il faut protéger tous les animaux en danger",
         fa="باید از همهٔ حیوانات در معرض خطر محافظت کرد",
         obs=[("2025-12", "prepmontcfca"), ("2026-04", "prepmontcfca"), ("2026-09", "tcfcad"),
              ("2026-12", "formation-tcfcanada")]),
    dict(id="T3-02", gran="Q", fl=7, sets=[],
         fr="Vivre dans un pays sans parler sa langue / connaître un pays sans sa langue",
         fa="زندگی در کشوری بدون دانستن زبانش",
         obs=[("2024-01", "formation-tcfcanada"), ("2024-07", "formation-tcfcanada"),
              ("2024-08", "formation-tcfcanada"), ("2024-11", "tcfcanada-preparation"),
              ("2026-11", "reussir"), ("2026-11", "world-today-news")]),   # + Sept 2022
    dict(id="T3-03", gran="F", fl=0, sets=[],
         fr="Peut-on vivre sans Internet ? / Internet nous rend-il heureux ?",
         fa="آیا می‌توان بدون اینترنت زندگی کرد؟ / اینترنت ما را خوشبخت‌تر می‌کند؟",
         obs=[("2024-01", "opal"), ("2024-01", "tcf-canada.ca"), ("2025-01", "formation-tcfcanada"),
              ("2026-11", "reussir")]),
    dict(id="T3-04", gran="F", fl=0, sets=["FEB26", "JUN26"],
         fr="Internet / réseaux sociaux : rapprochent-ils ou isolent-ils les gens ?",
         fa="اینترنت و شبکه‌های اجتماعی: نزدیک می‌کنند یا منزوی؟",
         obs=[("2025-10", "reussir"), ("2025-11", "tcf-canada.ca"), ("2025-11", "cenacle360"),
              ("2026-02", "reussir"), ("2026-06", "kruremi"), ("2026-11", "world-today-news")]),
    dict(id="T3-05", gran="F", fl=0, sets=["JUN26"],
         fr="Écrans / téléphone portable et enfants (temps d'écran, interdire, à l'école)",
         fa="صفحه‌نمایش و تلفن همراه برای کودکان",
         obs=[("2025-01", "tcfcanada-preparation"), ("2026-01", "tcf-canada.ca"), ("2026-06", "kruremi"),
              ("2026-10", "go-tcfcanada"), ("2026-11", "tcfca"), ("2026-11", "world-today-news")]),
    dict(id="T3-06", gran="F", fl=0, sets=[],
         fr="Le plus important : être heureux au travail / le salaire",
         fa="مهم‌ترین چیز: خوشحالی در کار یا حقوق؟",
         obs=[("2025-10", "tcf-canada.ca"), ("2026-01", "tcf-canada.ca"), ("2026-12", "formation-tcfcanada")]),
    dict(id="T3-07", gran="Q", fl=0, sets=[],
         fr="Lire est une perte de temps / utilité des livres aujourd'hui",
         fa="آیا کتاب خواندن اتلاف وقت است؟",
         obs=[("2025-10", "tcf-canada.ca"), ("2026-11", "tcfca"), ("2026-11", "world-today-news"),
              ("2026-12", "formation-tcfcanada")]),
    dict(id="T3-08", gran="Q", fl=7, sets=[],
         fr="Travailler jusqu'à 70 ans",
         fa="کار کردن تا ۷۰ سالگی",
         obs=[("2024-06", "reussir"), ("2025-01", "formation-tcfcanada"), ("2025-03", "tcf-canada.ca"),
              ("2025-05", "formation-tcfcanada"), ("2026-11", "tcfcad")]),   # + Dec 2022
    dict(id="T3-09", gran="Q", fl=9, sets=["FEB26"],
         fr="Vivre longtemps à l'étranger fait-il oublier sa culture d'origine ?",
         fa="آیا زندگی طولانی در خارج، فرهنگ اصلی را از یاد می‌برد؟",
         obs=[("2024-01", "opal"), ("2025-12", "tcf-canada.ca"), ("2026-02", "reussir")]),
    dict(id="T3-10", gran="F", fl=8, sets=["MAY26"],
         fr="S'adapter / s'intégrer dans un pays étranger (efforts du pays d'accueil)",
         fa="سازگاری و ادغام در کشور جدید",
         obs=[("2024-01", "tcf-canada.ca"), ("2025-11", "tcf-canada.ca"), ("2025-11", "cenacle360"),
              ("2026-05", "opal")]),
    dict(id="T3-11", gran="Q", fl=0, sets=["FEB26"],
         fr="Les transports publics devraient être gratuits",
         fa="حمل‌ونقل عمومی باید رایگان باشد",
         obs=[("2024-01", "tcf-canada.ca"), ("2026-02", "reussir"), ("2026-11", "reussir")]),
    dict(id="T3-12", gran="Q", fl=0, sets=["JUN26"],
         fr="Interdire / limiter les voitures dans les centres-villes",
         fa="ممنوعیت یا محدودیت خودرو در مرکز شهر",
         obs=[("2025-01", "prepmontcfca"), ("2026-01", "tcf-canada.ca"), ("2026-06", "kruremi")]),
    dict(id="T3-13", gran="F", fl=0, sets=[],
         fr="Vivre à l'étranger et carrière / trouver facilement du travail au Canada",
         fa="زندگی در خارج و موفقیت شغلی / یافتن کار در کانادا",
         obs=[("2024-12", "tcf-canada.ca"), ("2025-10", "tcf-canada.ca"), ("2025-11", "tcf-canada.ca"),
              ("2026-07", "reussir")]),
    dict(id="T3-14", gran="Q", fl=0, sets=[],
         fr="Faut-il être autoritaire / des règles strictes avec les enfants ?",
         fa="سخت‌گیری و قوانین سفت با کودکان",
         obs=[("2024-01", "tcf-canada.ca"), ("2026-01", "tcf-canada.ca"), ("2026-07", "reussir")]),
    dict(id="T3-15", gran="Q", fl=0, sets=["JUN26"],
         fr="Changer de métier / plusieurs métiers dans une carrière",
         fa="تغییر شغل در هر سن / چند شغل در یک عمر",
         obs=[("2024-01", "tcf-canada.ca"), ("2026-06", "kruremi")]),   # + Dec 2023
    dict(id="T3-16", gran="Q", fl=0, sets=[],
         fr="Télétravail (le limiter ? améliore-t-il l'équilibre ?)",
         fa="دورکاری",
         obs=[("2025-12", "tcf-canada.ca"), ("2026-11", "reussir")]),
    dict(id="T3-17", gran="Q", fl=0, sets=[],
         fr="Vivre en ville est plus stressant qu'à la campagne",
         fa="شهر پراسترس‌تر از روستاست",
         obs=[("2025-01", "formation-tcfcanada"), ("2025-11", "prepmontcfca")]),
    dict(id="T3-18", gran="F", fl=7, sets=["SEP26"],
         fr="Téléphone portable : en changer souvent / peut-on vivre sans ?",
         fa="تلفن همراه: تعویض مکرر یا زندگی بدون آن",
         obs=[("2026-09", "tcfcad"), ("2026-11", "world-today-news")]),
    dict(id="T3-19", gran="F", fl=0, sets=["MAY26"],
         fr="S'informer : refuser les actualités télévisées / médias sur Internet",
         fa="کسب خبر: اخبار تلویزیون یا رسانه‌های اینترنتی",
         obs=[("2024-12", "tcf-canada.ca"), ("2025-10", "reussir"), ("2026-05", "opal")]),
    dict(id="T3-20", gran="F", fl=0, sets=["MAY26"],
         fr="Animal de compagnie (personnes âgées ; en posséder un)",
         fa="حیوان خانگی (برای سالمندان؛ داشتن آن)",
         obs=[("2024-01", "opal"), ("2024-12", "prepmontcfca"), ("2024-12", "reussir"),
              ("2026-05", "reussir")]),
    dict(id="T3-21", gran="F", fl=0, sets=["MAY26"],
         fr="Partir vivre / étudier à l'étranger (motivations, avec ses proches)",
         fa="رفتن به خارج برای تحصیل یا زندگی با خانواده",
         obs=[("2025-01", "formation-tcfcanada"), ("2026-05", "reussir")]),
    dict(id="T3-22", gran="Q", fl=0, sets=[],
         fr="Prendre la décision de quitter son pays est facile",
         fa="تصمیم به ترک کشور آسان است",
         obs=[("2025-12", "tcf-canada.ca"), ("2026-11", "reussir"), ("2026-11", "world-today-news")]),
    dict(id="T3-23", gran="Q", fl=0, sets=[],
         fr="Les entreprises doivent-elles aider les nouveaux employés à s'intégrer ?",
         fa="شرکت‌ها و ادغام کارمندان جدید",
         obs=[("2025-10", "tcf-canada.ca"), ("2025-11", "prepmontcfca")]),
    dict(id="T3-24", gran="Q", fl=0, sets=[],
         fr="Il est plus facile de vivre seul(e) qu'en famille",
         fa="تنها زندگی کردن آسان‌تر از زندگی با خانواده است",
         obs=[("2025-10", "tcf-canada.ca"), ("2025-11", "prepmontcfca")]),
    dict(id="T3-25", gran="Q", fl=0, sets=[],
         fr="Vivre chez ses parents après 25 ans",
         fa="زندگی با والدین پس از ۲۵ سالگی",
         obs=[("2025-10", "reussir"), ("2026-01", "tcf-canada.ca"), ("2026-01", "go-tcfcanada")]),  # + Feb 2023
    dict(id="T3-26", gran="Q", fl=0, sets=[],
         fr="Les jeux d'argent / de hasard",
         fa="بازی‌های شانسی و قمار",
         obs=[("2024-01", "opal"), ("2024-12", "reussir")]),
    dict(id="T3-27", gran="F", fl=7, sets=[],
         fr="Le stress (méditation ; stress moteur positif ?)",
         fa="استرس (مدیتیشن؛ استرس مثبت)",
         obs=[("2026-01", "tcf-canada.net"), ("2026-07", "reussir")]),
    dict(id="T3-28", gran="Q", fl=8, sets=["JUN26"],
         fr="Tourisme (de masse) et protection de l'environnement",
         fa="گردشگری انبوه و محیط زیست",
         obs=[("2026-06", "kruremi")]),
    dict(id="T3-29", gran="F", fl=8, sets=[],
         fr="Jeux vidéo et enfants (violence / bienfaits)",
         fa="بازی‌های ویدئویی و کودکان",
         obs=[("2026-11", "tcfcad")]),
    dict(id="T3-30", gran="Q", fl=7, sets=[],
         fr="La liberté d'expression doit-elle avoir des limites ?",
         fa="آیا آزادی بیان باید محدود باشد؟",
         obs=[("2026-11", "go-tcfcanada")]),   # + Dec 2023; Nov 2026 attribution uncertain
    dict(id="T3-31", gran="F", fl=8, sets=[],
         fr="Engagement civique / action humanitaire / cause sociale prioritaire",
         fa="کار داوطلبانه، بشردوستانه و آرمان اجتماعی",
         obs=[("2025-10", "reussir"), ("2025-12", "tcf-canada.ca")]),
    dict(id="T3-32", gran="Q", fl=0, sets=[],
         fr="Faut-il faire de longues études pour gagner beaucoup d'argent ?",
         fa="آیا برای پول زیاد، تحصیلات طولانی لازم است؟",
         obs=[("2026-11", "tcfca"), ("2026-11", "world-today-news")]),
    dict(id="T3-33", gran="F", fl=0, sets=[],
         fr="Langues : les jeunes apprennent-ils plus facilement ? / est-ce difficile ?",
         fa="یادگیری زبان: جوان‌ها راحت‌ترند؟",
         obs=[("2025-01", "prepmontcfca"), ("2025-11", "tcf-canada.ca")]),
    dict(id="T3-34", gran="Q", fl=0, sets=[],
         fr="Jeunes qui travaillent pour financer leurs études",
         fa="جوانانی که برای هزینهٔ تحصیل کار می‌کنند",
         obs=[("2025-01", "prepmontcfca"), ("2025-12", "tcf-canada.ca")]),
    dict(id="T3-35", gran="F", fl=8, sets=[],
         fr="Voyages (utiles ? voyager seul ? l'anglais indispensable ?)",
         fa="سفر (مفید است؟ تنها سفر کردن؟ ضرورت انگلیسی؟)",
         obs=[("2025-01", "formation-tcfcanada"), ("2025-12", "tcf-canada.ca")]),
    dict(id="T3-36", gran="Q", fl=0, sets=[],
         fr="Bien manger est-il le facteur essentiel d'une bonne santé ?",
         fa="آیا خوب غذا خوردن مهم‌ترین عامل سلامت است؟",
         obs=[("2026-12", "formation-tcfcanada")]),   # task number unclear; Mocko July-2026 ranking
    dict(id="T3-37", gran="Q", fl=0, sets=["MAY26"],
         fr="Diversité sociale et culturelle à l'école",
         fa="تنوع اجتماعی و فرهنگی در مدرسه",
         obs=[("2026-05", "reussir")]),
    dict(id="T3-38", gran="Q", fl=0, sets=["MAY26"],
         fr="Obliger les organisations à former régulièrement leur personnel",
         fa="الزام سازمان‌ها به آموزش منظم کارکنان",
         obs=[("2026-05", "reussir")]),
    dict(id="T3-39", gran="Q", fl=0, sets=[],
         fr="Un monde sans frontières serait-il possible ?",
         fa="آیا جهانی بدون مرز ممکن است؟",
         obs=[("2025-11", "prepmontcfca")]),
    dict(id="T3-40", gran="Q", fl=0, sets=[],
         fr="Les nouvelles technologies détruisent-elles des emplois ?",
         fa="آیا فناوری‌های نو شغل‌ها را از بین می‌برند؟",
         obs=[("2026-11", "world-today-news")]),
    dict(id="T3-41", gran="Q", fl=0, sets=[],
         fr="La présence d'enfants facilite-t-elle l'intégration ?",
         fa="آیا داشتن فرزند ادغام را آسان‌تر می‌کند؟",
         obs=[("2026-11", "world-today-news")]),
    dict(id="T3-42", gran="Q", fl=0, sets=[],
         fr="Les zoos sont-ils nécessaires ?",
         fa="آیا باغ‌وحش‌ها لازم‌اند؟",
         obs=[("2026-11", "world-today-news")]),
    dict(id="T3-43", gran="Q", fl=0, sets=[],
         fr="Enfants et compétitions sportives",
         fa="کودکان و مسابقات ورزشی",
         obs=[("2026-11", "world-today-news")]),
    dict(id="T3-44", gran="Q", fl=0, sets=[],
         fr="Influence de la télévision sur l'éducation des enfants",
         fa="تأثیر تلویزیون بر تربیت کودکان",
         obs=[("2026-08", "tcfcad")]),
    dict(id="T3-45", gran="Q", fl=0, sets=[],
         fr="Donner de l'argent aux enfants pour leurs bonnes notes",
         fa="پول دادن به کودکان برای نمرهٔ خوب",
         obs=[("2025-01", "formation-tcfcanada"), ("2025-01", "tcfcanada-preparation")]),
    dict(id="T3-46", gran="Q", fl=0, sets=[],
         fr="Travailler avec des amis ou des proches",
         fa="کار کردن با دوستان یا خویشاوندان",
         obs=[("2025-11", "tcf-canada.ca")]),
    dict(id="T3-47", gran="Q", fl=0, sets=[],
         fr="Internet a-t-il modifié les comportements au travail ?",
         fa="اینترنت و تغییر رفتار در محیط کار",
         obs=[("2025-11", "tcf-canada.ca"), ("2025-11", "cenacle360")]),
    dict(id="T3-48", gran="Q", fl=0, sets=[],
         fr="Les caméras de surveillance améliorent-elles la sécurité ?",
         fa="دوربین‌های نظارتی و امنیت",
         obs=[("2025-11", "prepmontcfca")]),
    dict(id="T3-49", gran="Q", fl=0, sets=[],
         fr="Les sportifs gagnent trop d'argent",
         fa="ورزشکاران بیش از حد پول می‌گیرند",
         obs=[("2026-01", "tcf-canada.ca")]),
    dict(id="T3-50", gran="Q", fl=0, sets=[],
         fr="Le bio est-il réservé aux riches ?",
         fa="آیا غذای ارگانیک مخصوص ثروتمندان است؟",
         obs=[("2026-01", "tcf-canada.ca")]),
    dict(id="T3-51", gran="Q", fl=0, sets=[],
         fr="Une grande famille ou de vrais amis : qu'est-ce qui compte le plus ?",
         fa="خانوادهٔ بزرگ یا دوستان واقعی؟",
         obs=[("2026-01", "reussir")]),
    dict(id="T3-52", gran="Q", fl=0, sets=[],
         fr="Les jeunes sont de moins en moins polis",
         fa="جوانان کم‌ادب‌تر شده‌اند",
         obs=[("2024-01", "opal")]),
    dict(id="T3-53", gran="F", fl=0, sets=[],
         fr="Économie, pollution et environnement (mesures de votre pays)",
         fa="اقتصاد، آلودگی و محیط زیست",
         obs=[("2025-01", "formation-tcfcanada"), ("2025-12", "tcf-canada.ca")]),
    dict(id="T3-54", gran="Q", fl=0, sets=[],
         fr="Importance des vêtements dans nos sociétés",
         fa="اهمیت لباس در جامعهٔ امروز",
         obs=[("2025-12", "tcf-canada.ca")]),
    dict(id="T3-55", gran="Q", fl=0, sets=[],
         fr="Modes de consommation des pays développés",
         fa="الگوی مصرف در کشورهای توسعه‌یافته",
         obs=[("2026-11", "world-today-news")]),
    dict(id="T3-56", gran="Q", fl=0, sets=[],
         fr="Même salaire pour tous dans une entreprise",
         fa="حقوق برابر برای همه در شرکت",
         obs=[("2026-10", "tcfcad")]),
    dict(id="T3-57", gran="Q", fl=0, sets=[],
         fr="Les universités ont-elles besoin de plus de financement ?",
         fa="آیا دانشگاه‌ها بودجهٔ بیشتری لازم دارند؟",
         obs=[("2025-01", "prepmontcfca")]),
    dict(id="T3-58", gran="Q", fl=0, sets=[],
         fr="Quelles matières scolaires privilégier ?",
         fa="کدام دروس مدرسه اولویت دارند؟",
         obs=[("2025-10", "tcf-canada.ca")]),
    dict(id="T3-59", gran="Q", fl=7, sets=[],
         fr="Les adultes doivent-ils toujours dire la vérité aux enfants ?",
         fa="آیا بزرگ‌ترها همیشه باید به کودکان راست بگویند؟",
         obs=[]),   # FlexiLingo only (7 sources since Aug 2022), no dated month captured
    dict(id="T3-60", gran="Q", fl=8, sets=[],
         fr="Il n'est jamais trop tard pour apprendre",
         fa="برای یادگیری هیچ‌وقت دیر نیست",
         obs=[]),   # FlexiLingo only (8 sources since Sept 2023)
]

# ---------------------------------------------------------------------------
# MODEL
# ---------------------------------------------------------------------------

def midx(ym):
    y, m = ym.split("-")
    return int(y) * 12 + int(m) - 1


T_IDX = midx(TARGET)
W_LO, W_HI = midx(WINDOW[0]), midx(WINDOW[1])
JAN_IDX = {midx(j) for j in JANUARIES}


def raw_features(item, obs, hl):
    """Raw (un-normalised) features for one item from a list of observations."""
    in_win = [(m, s) for (m, s) in obs if W_LO <= midx(m) <= W_HI]
    months = sorted({midx(m) for (m, _) in in_win})
    sites = {s for (_, s) in in_win}
    # recency: Dec 2026 weight 1, halves every `hl` months going back
    rec = sum(0.5 ** ((T_IDX - 1 - mi) / hl) for mi in months)
    set_score = 1.0 - math.prod(1.0 - SET_STRENGTH[h] for h in item["sets"]) if item["sets"] else 0.0
    return {
        "M": len(months),
        "R": rec,
        "SET": set_score,
        "SRC": len(sites),
        "FL": item["fl"],
        "JAN": len(JAN_IDX.intersection(months)),
    }


def normalise(raws):
    """Map raw features to [0, 1] within one task."""
    mmax = max(r["M"] for r in raws) or 1
    rmax = max(r["R"] for r in raws) or 1
    smax = max(r["SRC"] for r in raws) or 1
    setmax = max(r["SET"] for r in raws) or 1
    out = []
    for r in raws:
        out.append({
            "M": math.log1p(r["M"]) / math.log1p(mmax),      # diminishing returns
            "R": r["R"] / rmax,
            "SET": r["SET"] / setmax,
            "SRC": math.log1p(r["SRC"]) / math.log1p(smax),  # diminishing returns
            "FL": r["FL"] / FL_MAX,
            "JAN": r["JAN"] / 3.0,
        })
    return out


def scores(items, weights, hl, obs_override=None):
    raws = [raw_features(it, (obs_override[i] if obs_override else it["obs"]), hl)
            for i, it in enumerate(items)]
    norm = normalise(raws)
    sc = [100.0 * sum(weights[k] * n[k] for k in FEATURES) for n in norm]
    return sc, raws, norm


def ranks(sc):
    order = sorted(range(len(sc)), key=lambda i: (-sc[i], i))
    r = [0] * len(sc)
    for pos, i in enumerate(order, start=1):
        r[i] = pos
    return r


def dirichlet(rng, alpha):
    g = [rng.gammavariate(a, 1.0) for a in alpha]
    s = sum(g)
    return [x / s for x in g]


def monte_carlo(items, rng, n=N_SIM, conc=20.0, keep_p=0.8):
    """Joint uncertainty: weights ~ Dirichlet(conc * base weights) and each
    (month, site) observation independently kept with probability keep_p."""
    alpha = [conc * BASE_W[k] for k in FEATURES]
    top = [0] * len(items)
    rank_draws = [[] for _ in items]
    for _ in range(n):
        wv = dirichlet(rng, alpha)
        w = dict(zip(FEATURES, wv))
        obs = [[o for o in it["obs"] if rng.random() < keep_p] for it in items]
        sc, _, _ = scores(items, w, HALF_LIFE, obs_override=obs)
        rk = ranks(sc)
        for i, r in enumerate(rk):
            rank_draws[i].append(r)
            if r <= TOP_K:
                top[i] += 1
    p_top = [t / n for t in top]
    med = [statistics.median(d) for d in rank_draws]
    q10 = [sorted(d)[int(0.10 * n)] for d in rank_draws]
    q90 = [sorted(d)[int(0.90 * n) - 1] for d in rank_draws]
    return p_top, med, q10, q90


def backtest(items, cutoff, targets, k=TOP_K, set_members=None):
    """Pseudo out-of-sample check: score items with data up to `cutoff` only,
    then count how many top-k items were actually reported in the `targets`
    months, compared with the random expectation. FlexiLingo is never used
    (its counts include reports made after the cutoff). If `set_members` is
    None the SET feature is dropped too; otherwise SET = 1 for the members of
    the recycled set that was already known at the cutoff."""
    c_idx = midx(cutoff)
    tgt = {midx(t) for t in targets}
    if set_members is None:
        w = {"M": .25 / .65, "R": .25 / .65, "SET": 0.0, "SRC": .10 / .65, "JAN": .05 / .65}
        set_members = set()
    else:   # same rule as the live model: the latest OPAL-labelled recycled set known at cutoff
        w = {"M": .25 / .90, "R": .25 / .90, "SET": .25 / .90, "SRC": .10 / .90, "JAN": .05 / .90}
    raws = []
    for it in items:
        past = [(m, s) for (m, s) in it["obs"] if W_LO <= midx(m) <= c_idx]
        months = sorted({midx(m) for (m, _) in past})
        raws.append({
            "M": len(months),
            "R": sum(0.5 ** ((c_idx - mi) / HALF_LIFE) for mi in months),
            "SRC": len({s for (_, s) in past}),
            "JAN": len(JAN_IDX.intersection(months)),
        })
    mmax = max(r["M"] for r in raws) or 1
    rmax = max(r["R"] for r in raws) or 1
    smax = max(r["SRC"] for r in raws) or 1
    sc = []
    for it, r in zip(items, raws):
        sc.append(w["M"] * math.log1p(r["M"]) / math.log1p(mmax) + w["R"] * r["R"] / rmax +
                  w["SET"] * (1.0 if it["id"] in set_members else 0.0) +
                  w["SRC"] * math.log1p(r["SRC"]) / math.log1p(smax) + w["JAN"] * r["JAN"] / 3.0)
    rk = ranks(sc)
    hit = [any(midx(m) in tgt for (m, _) in it["obs"]) for it in items]
    n_hit = sum(hit)
    top_hits = sum(1 for i in range(len(items)) if rk[i] <= k and hit[i])
    expected = k * n_hit / len(items)
    hits_ids = [items[i]["id"] for i in sorted(range(len(items)), key=lambda j: rk[j]) if rk[i] <= k and hit[i]]
    return dict(cutoff=cutoff, targets=f"{targets[0]}..{targets[-1]}", n_items=len(items),
                n_hit=n_hit, top_hits=top_hits, expected=round(expected, 1),
                precision=round(top_hits / k, 2), recall=round(top_hits / n_hit, 2) if n_hit else 0,
                lift=round(top_hits / expected, 2) if expected else 0, hits=" ".join(hits_ids))


def tier(p):
    if p >= 0.75:
        return "high"
    if p >= 0.40:
        return "medium"
    return "lower"


def run_task(name, items, rng):
    res = {}
    for sname, cfg in SCENARIOS.items():
        sc, raws, norm = scores(items, cfg["w"], cfg["hl"])
        res[sname] = dict(score=sc, rank=ranks(sc), raw=raws, norm=norm)
    p_top, med, q10, q90 = monte_carlo(items, rng)
    alt = [s for s in SCENARIOS if s != "BASE"]
    rows = []
    for i, it in enumerate(items):
        raw = res["BASE"]["raw"][i]
        months = sorted({m for (m, _) in it["obs"] if W_LO <= midx(m) <= W_HI})
        rows.append(dict(
            task=name, id=it["id"], fr=it["fr"], fa=it["fa"], gran=it["gran"],
            months=" ".join(months), M=raw["M"], R=round(raw["R"], 3), SRC=raw["SRC"],
            FL=raw["FL"], JAN=raw["JAN"], SETS="+".join(it["sets"]) or "-",
            SETv=round(raw["SET"], 3),
            score=round(res["BASE"]["score"][i], 1), rank=res["BASE"]["rank"][i],
            alt_top=sum(1 for s in alt if res[s]["rank"][i] <= TOP_K),
            p_top=round(p_top[i], 3), med_rank=med[i], q10=q10[i], q90=q90[i],
            tier=tier(p_top[i]),
            **{f"rank_{s}": res[s]["rank"][i] for s in alt},
        ))
    rows.sort(key=lambda r: r["rank"])
    return rows, alt


def md_table(rows, alt, n):
    hdr = ("| # | ID | Sujet (FR) | Gloss (FA) | Score | Tier | P(top15) | Rank 80% | Alt top15 | "
           "Months | Sites | FL | Jan | Sets |")
    sep = "|" + "---|" * 14
    lines = [hdr, sep]
    for r in rows[:n]:
        lines.append(
            f"| {r['rank']} | {r['id']} | {r['fr']} | {r['fa']} | {r['score']} | {r['tier']} | "
            f"{r['p_top']:.2f} | {r['q10']}-{r['q90']} | {r['alt_top']}/{len(alt)} | "
            f"{r['M']} | {r['SRC']} | {r['FL'] or '-'} | {r['JAN']} | {r['SETS']} |")
    return "\n".join(lines)


def md_sensitivity(rows, alt, n):
    hdr = "| ID | Sujet | BASE | " + " | ".join(alt) + " | MC median |"
    sep = "|" + "---|" * (len(alt) + 4)
    lines = [hdr, sep]
    for r in rows[:n]:
        lines.append(f"| {r['id']} | {r['fr'][:48]} | {r['rank']} | " +
                     " | ".join(str(r[f'rank_{s}']) for s in alt) + f" | {r['med_rank']} |")
    return "\n".join(lines)


def main():
    rng = random.Random(SEED)
    t2_rows, alt = run_task("T2", T2, rng)
    t3_rows, _ = run_task("T3", T3, rng)

    out = []
    out.append("# TCF Canada EO - January 2027 scoring model output\n")
    out.append(f"Generated by prediction_model.py (seed {SEED}, {N_SIM} Monte Carlo draws, "
               f"top-K = {TOP_K}, half-life = {HALF_LIFE} months, target = {TARGET}).\n")
    out.append("Score = 100 x (0.25*M + 0.25*R + 0.25*SET + 0.10*SRC + 0.10*FL + 0.05*JAN), "
               "each feature normalised to [0,1] within the task.\n")
    out.append("M = log1p(distinct months 2024-01..2026-12)/log1p(max); R = sum over months of "
               "0.5^((Dec2026 - month)/half-life), divided by max; SET = noisy-OR of set strengths "
               f"{SET_STRENGTH}, divided by max; SRC = log1p(distinct sites)/log1p(max); "
               "FL = FlexiLingo count/9; JAN = past Januaries (of 3) with the item.\n")
    out.append("Tier rule (fixed before looking at results): high if P(top15) >= 0.75, "
               "medium if 0.40-0.75, lower otherwise. P(top15) comes from the Monte Carlo "
               "(Dirichlet weights around the base weights, concentration 20, plus random "
               "deletion of 20% of the (month, site) observations in each draw). "
               "'Rank 80%' = 10th-90th percentile of simulated ranks. "
               f"'Alt top15' = number of the {len(alt)} alternative scenarios "
               f"({', '.join(alt)}) in which the item stays in the top 15.\n")
    out.append("Caution: scores are relative rankings of candidate recollections compiled by "
               "unofficial prep sites, not probabilities and not leaked exam content.\n")

    out.append("\n## Tache 2 - top 20\n")
    out.append(md_table(t2_rows, alt, 20))
    out.append("\n\n## Tache 3 - top 20\n")
    out.append(md_table(t3_rows, alt, 20))
    out.append("\n\n## Sensitivity - ranks under each scenario (Tache 2, top 20 by base)\n")
    out.append(md_sensitivity(t2_rows, alt, 20))
    out.append("\n\n## Sensitivity - ranks under each scenario (Tache 3, top 20 by base)\n")
    out.append(md_sensitivity(t3_rows, alt, 20))
    out.append("\n\n## Back-test (pseudo out-of-sample)\n")
    out.append("Items are scored with observations up to the cutoff month only. FlexiLingo is "
               "always dropped (its counts include later reports). Variant 'freq' also drops SET. "
               "Variant 'freq+set' adds SET using the same rule as the live model, i.e. the most "
               "recent set that OPAL had relabelled as recycled by the cutoff: for Jan 2026 the "
               "'combinaison de septembre 2025' (relabelled Nov 2025); for Sep-Dec 2026 the "
               "'combinaison de mai 2026' (relabelled Aug 2026). 'Hits' = top-15 items actually "
               "reported in the target months; 'expected' = hits a random top-15 would get. "
               "Caveat: the item universe was built with hindsight from the same notes.\n")
    out.append("| Task | Variant | Cutoff | Target months | Items | Items reported in target | "
               "Top-15 hits | Random expectation | Precision@15 | Recall | Lift | Hit IDs |")
    out.append("|" + "---|" * 12)
    # OPAL "combinaison de septembre 2025" content (Sept 2025 + Nov 2025 pages):
    # new job, sale before moving abroad, flat-share offer, private music lessons, volunteering.
    sep25_t2 = {"T2-10", "T2-12", "T2-03", "T2-18", "T2-42"}
    may26_t2 = {it["id"] for it in T2 if "MAY26" in it["sets"]}
    may26_t3 = {it["id"] for it in T3 if "MAY26" in it["sets"]}
    bt_cfg = [
        ("T2", T2, "2025-12", ["2026-01"], sep25_t2),
        ("T2", T2, "2026-08", ["2026-09", "2026-10", "2026-11", "2026-12"], may26_t2),
        ("T3", T3, "2025-12", ["2026-01"], set()),   # no Tache 3 content known for the Sept 2025 set
        ("T3", T3, "2026-08", ["2026-09", "2026-10", "2026-11", "2026-12"], may26_t3),
    ]
    bts = []
    for name, items, cutoff, targets, members in bt_cfg:
        for variant, mem in (("freq", None), ("freq+set", members)):
            b = backtest(items, cutoff, targets, set_members=mem)
            bts.append((name, variant, b))
            out.append(f"| {name} | {variant} | {b['cutoff']} | {b['targets']} | {b['n_items']} | "
                       f"{b['n_hit']} | {b['top_hits']} | {b['expected']} | {b['precision']} | "
                       f"{b['recall']} | {b['lift']} | {b['hits']} |")
    out.append("\n\n## Full ranking - Tache 2\n")
    out.append(md_table(t2_rows, alt, len(t2_rows)))
    out.append("\n\n## Full ranking - Tache 3\n")
    out.append(md_table(t3_rows, alt, len(t3_rows)))
    out.append("\n\n## Months per item (in-window)\n")
    for r in t2_rows + t3_rows:
        out.append(f"- {r['id']} {r['fr']}: {r['months'] or '(none dated)'}")
    text = "\n".join(out) + "\n"

    with open(os.path.join(HERE, "prediction_output.md"), "w", encoding="utf-8") as f:
        f.write(text)
    fields = list(t2_rows[0].keys())
    with open(os.path.join(HERE, "prediction_scores.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        for r in t2_rows + t3_rows:
            wr.writerow(r)

    # console summary
    for name, rows in (("TACHE 2", t2_rows), ("TACHE 3", t3_rows)):
        print(f"\n=== {name} (top 20) ===")
        print(f"{'#':>2} {'ID':6} {'score':>5} {'tier':6} {'Ptop':>5} {'r80':>7} {'alt':>4}  sujet")
        for r in rows[:20]:
            print(f"{r['rank']:>2} {r['id']:6} {r['score']:>5} {r['tier']:6} {r['p_top']:>5.2f} "
                  f"{str(r['q10'])+'-'+str(r['q90']):>7} {r['alt_top']:>2}/{len(alt)}  {r['fr']}")
    print("\n=== BACK-TEST ===")
    for name, variant, b in bts:
        print(f"{name} {variant:8} cutoff {b['cutoff']} -> {b['targets']}: {b['top_hits']}/{TOP_K} hits "
              f"(random {b['expected']}), recall {b['recall']}, lift {b['lift']}")
    print("\nWrote prediction_output.md and prediction_scores.csv")


if __name__ == "__main__":
    main()
