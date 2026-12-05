"""The lakes of the Alplakes lake model (Eawag) that lie in Switzerland.

Generated from the Alplakes metadata (CC BY 4.0): the key of the 1D model
(Simstrat), the lake's name in four languages, a point on the lake, its
elevation (m a.s.l.), area (km²) and maximum depth (m), and the depth (m) of
the model's top layer, which the integration reads as the surface. A lake
the model computes in basins is listed once per basin.
"""
from __future__ import annotations

from typing import Any

LAKES: dict[str, dict[str, Any]] = {
    "amsoldingersee": {
        "names": {"de": "Amsoldingersee", "en": "Amsoldingersee", "fr": "Amsoldingersee", "it": "Amsoldingersee"},
        "latitude": 46.725, "longitude": 7.576, "elevation": 641.0,
        "area": 0.3807, "max_depth": 13.9, "depth": 0.5,
    },
    "barchetsee": {
        "names": {"de": "Barchetsee", "en": "Barchetsee", "fr": "Barchetsee", "it": "Barchetsee"},
        "latitude": 47.615, "longitude": 8.753, "elevation": 463.9,
        "area": 0.0106, "max_depth": 7.0, "depth": 0.25,
    },
    "bichelsee": {
        "names": {"de": "Bichelsee", "en": "Bichelsee", "fr": "Bichelsee", "it": "Bichelsee"},
        "latitude": 47.457, "longitude": 8.9, "elevation": 590.6,
        "area": 0.093, "max_depth": 7.0, "depth": 0.25,
    },
    "burgseeli": {
        "names": {"de": "Burgseeli", "en": "Burgseeli", "fr": "Burgseeli", "it": "Burgseeli"},
        "latitude": 46.697, "longitude": 7.886, "elevation": 612.9,
        "area": 0.0525, "max_depth": 19.1, "depth": 0.5,
    },
    "burgaschisee": {
        "names": {"de": "Burgäschisee", "en": "Burgäschisee", "fr": "Burgäschisee", "it": "Burgäschisee"},
        "latitude": 47.169, "longitude": 7.669, "elevation": 464.7,
        "area": 0.206, "max_depth": 30, "depth": 1.0,
    },
    "chlimoossee": {
        "names": {"de": "Chli Moossee", "en": "Chli Moossee", "fr": "Chli Moossee", "it": "Chli Moossee"},
        "latitude": 47.026, "longitude": 7.469, "elevation": 520.6,
        "area": 0.0171, "max_depth": 3, "depth": 0.1,
    },
    "dittligsee": {
        "names": {"de": "Dittligsee", "en": "Dittligsee", "fr": "Dittligsee", "it": "Dittligsee"},
        "latitude": 46.756, "longitude": 7.534, "elevation": 652.0,
        "area": 0.0602, "max_depth": 16.4, "depth": 0.5,
    },
    "egelsee": {
        "names": {"de": "Egelsee", "en": "Egelsee", "fr": "Egelsee", "it": "Egelsee"},
        "latitude": 47.257, "longitude": 8.818, "elevation": 494.4,
        "area": 0.0428, "max_depth": 6.0, "depth": 0.25,
    },
    "geistsee": {
        "names": {"de": "Geistsee", "en": "Geistsee", "fr": "Geistsee", "it": "Geistsee"},
        "latitude": 46.761, "longitude": 7.535, "elevation": 660,
        "area": 0.0095, "max_depth": 6.5, "depth": 0.25,
    },
    "gerzensee": {
        "names": {"de": "Gerzensee", "en": "Gerzensee", "fr": "Gerzensee", "it": "Gerzensee"},
        "latitude": 46.83, "longitude": 7.547, "elevation": 592.4,
        "area": 0.252, "max_depth": 10.7, "depth": 0.5,
    },
    "greifensee": {
        "names": {"de": "Greifensee", "en": "Greifensee", "fr": "Lac de Greifen", "it": "Lago di Greifen"},
        "latitude": 47.36, "longitude": 8.68, "elevation": 435,
        "area": 8.45, "max_depth": 32, "depth": 1.0,
    },
    "hasenseeost": {
        "names": {"de": "Hasensee Ost", "en": "Hasensee Ost", "fr": "Hasensee Ost", "it": "Hasensee Ost"},
        "latitude": 47.607, "longitude": 8.832, "elevation": 435.0,
        "area": 0.07, "max_depth": 5.8, "depth": 0.25,
    },
    "hasenseewest": {
        "names": {"de": "Hasensee West", "en": "Hasensee West", "fr": "Hasensee West", "it": "Hasensee West"},
        "latitude": 47.608, "longitude": 8.827, "elevation": 435.0,
        "area": 0.041, "max_depth": 7.3, "depth": 0.25,
    },
    "hauptwilerweiher": {
        "names": {"de": "Hauptwiler Weiher", "en": "Hauptwiler Weiher", "fr": "Hauptwiler Weiher", "it": "Hauptwiler Weiher"},
        "latitude": 47.48, "longitude": 9.256, "elevation": 545.1,
        "area": 0.023, "max_depth": 3.0, "depth": 0.1,
    },
    "hugiweiher": {
        "names": {"de": "Hugiweiher", "en": "Hugiweiher", "fr": "Hugiweiher", "it": "Hugiweiher"},
        "latitude": 47.572, "longitude": 8.861, "elevation": 382.0,
        "area": 0.01, "max_depth": 4.0, "depth": 0.1,
    },
    "husemersee": {
        "names": {"de": "Husemersee", "en": "Husemersee", "fr": "Husemersee", "it": "Husemersee"},
        "latitude": 47.622, "longitude": 8.705, "elevation": 409.6,
        "area": 0.0799, "max_depth": 14.3, "depth": 0.5,
    },
    "huttnersee": {
        "names": {"de": "Hüttnersee", "en": "Hüttnersee", "fr": "Hüttnersee", "it": "Hüttnersee"},
        "latitude": 47.183, "longitude": 8.675, "elevation": 658.3,
        "area": 0.165, "max_depth": 13.3, "depth": 0.5,
    },
    "huttwilersee": {
        "names": {"de": "Hüttwilersee", "en": "Hüttwilersee", "fr": "Hüttwilersee", "it": "Hüttwilersee"},
        "latitude": 47.61, "longitude": 8.844, "elevation": 434.0,
        "area": 0.34, "max_depth": 15, "depth": 0.5,
    },
    "inkwilersee": {
        "names": {"de": "Inkwilersee", "en": "Inkwilersee", "fr": "Lac d'Inkwil", "it": "Inkwilersee"},
        "latitude": 47.198, "longitude": 7.664, "elevation": 461.0,
        "area": 0.1016, "max_depth": 5.0, "depth": 0.1,
    },
    "klontalersee": {
        "names": {"de": "Klöntalersee", "en": "Klöntalersee", "fr": "Lac du Klöntal", "it": "Lago di Klöntal"},
        "latitude": 47.032, "longitude": 8.994, "elevation": 848.0,
        "area": 3.3, "max_depth": 45.0, "depth": 1.0,
    },
    "bret": {
        "names": {"de": "Lac de Bret", "en": "Lac de Bret", "fr": "Lac de Bret", "it": "Lac de Bret"},
        "latitude": 46.514, "longitude": 6.773, "elevation": 674.0,
        "area": 0.5, "max_depth": 20, "depth": 0.5,
    },
    "bretaye": {
        "names": {"de": "Lac de Bretaye", "en": "Lac de Bretaye", "fr": "Lac de Bretaye", "it": "Lac de Bretaye"},
        "latitude": 46.326, "longitude": 7.072, "elevation": 1780.0,
        "area": 0.045, "max_depth": 9, "depth": 0.25,
    },
    "joux": {
        "names": {"de": "Lac de Joux", "en": "Lac de Joux", "fr": "Lac de Joux", "it": "Lago di Joux"},
        "latitude": 46.64, "longitude": 6.29, "elevation": 1004,
        "area": 9.5, "max_depth": 32, "depth": 1.0,
    },
    "chavonnes": {
        "names": {"de": "Lac des Chavonnes", "en": "Lac des Chavonnes", "fr": "Lac des Chavonnes", "it": "Lac des Chavonnes"},
        "latitude": 46.333, "longitude": 7.086, "elevation": 1690.0,
        "area": 0.051, "max_depth": 30, "depth": 1.0,
    },
    "lioson": {
        "names": {"de": "Lac Lioson", "en": "Lac Lioson", "fr": "Lac Lioson", "it": "Lac Lioson"},
        "latitude": 46.386, "longitude": 7.129, "elevation": 1848.0,
        "area": 0.065, "max_depth": 28, "depth": 1.0,
    },
    "barone": {
        "names": {"de": "Lago Barone", "en": "Lago Barone", "fr": "Lago Barone", "it": "Lago Barone"},
        "latitude": 46.402, "longitude": 8.752, "elevation": 2391.0,
        "area": 0.069, "max_depth": 56, "depth": 1.0,
    },
    "poschiavo": {
        "names": {"de": "Lago di Poschiavo", "en": "Lago di Poschiavo", "fr": "Lago di Poschiavo", "it": "Lago di Poschiavo"},
        "latitude": 46.279, "longitude": 10.098, "elevation": 962.0,
        "area": 1.98, "max_depth": 85.0, "depth": 1.0,
    },
    "sassolo": {
        "names": {"de": "Lago di Sassolo", "en": "Lago di Sassolo", "fr": "Lago di Sassolo", "it": "Lago di Sassolo"},
        "latitude": 46.476, "longitude": 8.593, "elevation": 2074.0,
        "area": 0.053, "max_depth": 33, "depth": 1.0,
    },
    "tome": {
        "names": {"de": "Lago di Tome", "en": "Lago di Tome", "fr": "Lago di Tome", "it": "Lago di Tome"},
        "latitude": 46.363, "longitude": 8.69, "elevation": 1692.0,
        "area": 0.058, "max_depth": 38, "depth": 1.0,
    },
    "superiore": {
        "names": {"de": "Lago Superiore", "en": "Lago Superiore", "fr": "Lago Superiore", "it": "Lago Superiore"},
        "latitude": 46.476, "longitude": 8.585, "elevation": 2128.0,
        "area": 0.079, "max_depth": 29, "depth": 1.0,
    },
    "aegeri": {
        "names": {"de": "Ägerisee", "en": "Lake Aegeri", "fr": "Lac d'Ägeri", "it": "Lago di Ägeri"},
        "latitude": 47.125, "longitude": 8.62, "elevation": 724,
        "area": 7.3, "max_depth": 83, "depth": 1.0,
    },
    "lucernealpnachersee": {
        "names": {"de": "Alpnachersee", "en": "Lake Alpnach", "fr": "Lac d'Alpnach", "it": "Lago Alpnach"},
        "latitude": 46.968, "longitude": 8.321, "elevation": 434.0,
        "area": 4.5, "max_depth": 35.0, "depth": 1.0,
    },
    "baldegg": {
        "names": {"de": "Baldeggersee", "en": "Lake Baldegg", "fr": "Lac de Baldegg", "it": "Lago di Baldegg"},
        "latitude": 47.197, "longitude": 8.261, "elevation": 463.0,
        "area": 5.2, "max_depth": 66.0, "depth": 1.0,
    },
    "biel": {
        "names": {"de": "Bielersee", "en": "Lake Biel", "fr": "Lac de Bienne", "it": "Lago di Bienne"},
        "latitude": 47.08, "longitude": 7.17, "elevation": 429,
        "area": 39.3, "max_depth": 74, "depth": 1.0,
    },
    "brenet": {
        "names": {"de": "Lac Brenet", "en": "Lake Brenet", "fr": "Lac Brenet", "it": "Lago Brenet"},
        "latitude": 46.673, "longitude": 6.323, "elevation": 1002.0,
        "area": 0.65, "max_depth": 18, "depth": 0.5,
    },
    "brienz": {
        "names": {"de": "Brienzersee", "en": "Lake Brienz", "fr": "Lac de Brienz", "it": "Lago di Brienz"},
        "latitude": 46.718, "longitude": 7.952, "elevation": 564.0,
        "area": 29.8, "max_depth": 259.0, "depth": 1.0,
    },
    "cadagno": {
        "names": {"de": "Cadagnosee", "en": "Lake Cadagno", "fr": "Lac de Cadagno", "it": "Lago di Cadagno"},
        "latitude": 46.55, "longitude": 8.712, "elevation": 1921.0,
        "area": 0.26, "max_depth": 21.0, "depth": 1.0,
    },
    "champfer": {
        "names": {"de": "Champfèrersee", "en": "Lake Champfèr", "fr": "Lej da Champfer", "it": "Lej da Champfer"},
        "latitude": 46.469, "longitude": 9.806, "elevation": 1791.0,
        "area": 0.51, "max_depth": 34.0, "depth": 1.0,
    },
    "lowerconstance": {
        "names": {"de": "Bodensee (Untersee)", "en": "Lake Constance (lower lake)", "fr": "Lac de Constance (lac inférieur)", "it": "Lago di Costanza (lago inferiore)"},
        "latitude": 47.629, "longitude": 9.374, "elevation": 395.0,
        "area": 473.0, "max_depth": 251.0, "depth": 1.0,
    },
    "upperconstance": {
        "names": {"de": "Bodensee (Obersee)", "en": "Lake Constance (upper lake)", "fr": "Lac de Constance (lac supérieur)", "it": "Lago di Costanza (lago superiore)"},
        "latitude": 47.629, "longitude": 9.374, "elevation": 395.0,
        "area": 473.0, "max_depth": 251.0, "depth": 1.0,
    },
    "geneva": {
        "names": {"de": "Genfersee", "en": "Lake Geneva", "fr": "Le Léman", "it": "Lago Lemano"},
        "latitude": 46.45, "longitude": 6.5, "elevation": 372,
        "area": 580, "max_depth": 310, "depth": 1.0,
    },
    "hallwil": {
        "names": {"de": "Hallwilersee", "en": "Lake Hallwil", "fr": "Lac de Hallwil", "it": "Lago di Hallwil"},
        "latitude": 47.28, "longitude": 8.22, "elevation": 449,
        "area": 10.3, "max_depth": 48, "depth": 1.0,
    },
    "lauerz": {
        "names": {"de": "Lauerzersee", "en": "Lake Lauerz", "fr": "Lac de Lauerz", "it": "Lago di Lauerz"},
        "latitude": 47.03, "longitude": 8.607, "elevation": 447.0,
        "area": 3.07, "max_depth": 14.0, "depth": 1.0,
    },
    "lucernegersauerandtreibbecken": {
        "names": {"de": "Vierwaldstättersee (Gersauer- und Treibbecken)", "en": "Lake Lucerne (Gersau and Treib basin)", "fr": "Lac des Quatre-Cantons (bassins de Gersau et de Treib)", "it": "Lago dei Quattro Cantoni (bacini di Gersau e di Treib)"},
        "latitude": 47.016, "longitude": 8.429, "elevation": 434.0,
        "area": 111.0, "max_depth": 214.0, "depth": 1.0,
    },
    "lucernekreuztrichterandvitznauerbecken": {
        "names": {"de": "Vierwaldstättersee (Kreuztrichter und Vitznauerbecken)", "en": "Lake Lucerne (Kreuztrichter and Vitznau basin)", "fr": "Lac des Quatre-Cantons (Kreuztrichter et bassin de Vitznau)", "it": "Lago dei Quattro Cantoni (Kreuztrichter e bacino di Vitznau)"},
        "latitude": 47.016, "longitude": 8.429, "elevation": 434.0,
        "area": 111.0, "max_depth": 214.0, "depth": 1.0,
    },
    "lucerneurnersee": {
        "names": {"de": "Vierwaldstättersee (Urnersee)", "en": "Lake Lucerne (Lake Uri)", "fr": "Lac des Quatre-Cantons (lac d'Uri)", "it": "Lago dei Quattro Cantoni (lago di Uri)"},
        "latitude": 47.016, "longitude": 8.429, "elevation": 434.0,
        "area": 111.0, "max_depth": 214.0, "depth": 1.0,
    },
    "upperlugano": {
        "names": {"de": "Luganersee (Nordbecken)", "en": "Lake Lugano (northern basin)", "fr": "Lac de Lugano (bassin nord)", "it": "Lago di Lugano (bacino nord)"},
        "latitude": 45.99, "longitude": 8.97, "elevation": 271,
        "area": 48.7, "max_depth": 288, "depth": 1.0,
    },
    "lowerlugano": {
        "names": {"de": "Luganersee (Südbecken)", "en": "Lake Lugano (southern basin)", "fr": "Lac de Lugano (bassin sud)", "it": "Lago di Lugano (bacino sud)"},
        "latitude": 45.99, "longitude": 8.97, "elevation": 271,
        "area": 48.7, "max_depth": 288, "depth": 1.0,
    },
    "lungern": {
        "names": {"de": "Lungerersee", "en": "Lake Lungern", "fr": "Lac de Lungern", "it": "Lago di Lungern"},
        "latitude": 46.799, "longitude": 8.161, "elevation": 688.0,
        "area": 2.0, "max_depth": 68.0, "depth": 1.0,
    },
    "maggiore": {
        "names": {"de": "Langensee", "en": "Lake Maggiore", "fr": "Lac Majeur", "it": "Lago Maggiore"},
        "latitude": 45.964, "longitude": 8.645, "elevation": 193.0,
        "area": 212.5, "max_depth": 372.0, "depth": 1.0,
    },
    "murten": {
        "names": {"de": "Murtensee", "en": "Lake Murten", "fr": "Lac de Morat", "it": "Lago di Morat"},
        "latitude": 46.93, "longitude": 7.08, "elevation": 429,
        "area": 22.8, "max_depth": 45, "depth": 1.0,
    },
    "neuchatel": {
        "names": {"de": "Neuenburgersee", "en": "Lake Neuchâtel", "fr": "Lac de Neuchâtel ", "it": "Lago di Neuchâtel"},
        "latitude": 46.904, "longitude": 6.843, "elevation": 429.0,
        "area": 218.3, "max_depth": 152.0, "depth": 1.0,
    },
    "oeschinensee": {
        "names": {"de": "Oeschinensee", "en": "Lake Oeschinen", "fr": "Lac d'Oeschinen", "it": "Lago di Oeschinen"},
        "latitude": 46.498, "longitude": 7.727, "elevation": 1578.0,
        "area": 1.115, "max_depth": 56.0, "depth": 1.0,
    },
    "gruyere": {
        "names": {"de": "Greyerzersee", "en": "Lake of Gruyère", "fr": "Lac de la Gruyère", "it": "Lago di Gruyère"},
        "latitude": 46.708, "longitude": 7.095, "elevation": 677.0,
        "area": 9.6, "max_depth": 75.0, "depth": 1.0,
    },
    "pfaffikon": {
        "names": {"de": "Pfäffikersee", "en": "Lake Pfäffikon", "fr": "Lac de Pfäffikon", "it": "Lago di Pfäffikon"},
        "latitude": 47.352, "longitude": 8.784, "elevation": 537.0,
        "area": 3.3, "max_depth": 36.0, "depth": 1.0,
    },
    "sarnen": {
        "names": {"de": "Sarnersee", "en": "Lake Sarnen", "fr": "Lac de Sarnen", "it": "Lago di Sarnen"},
        "latitude": 46.865, "longitude": 8.204, "elevation": 469.0,
        "area": 7.5, "max_depth": 51.0, "depth": 1.0,
    },
    "sempach": {
        "names": {"de": "Sempachersee", "en": "Lake Sempach", "fr": "Lac de Sempach", "it": "Lago di Sempach"},
        "latitude": 47.14, "longitude": 8.159, "elevation": 504.0,
        "area": 14.5, "max_depth": 87.0, "depth": 1.0,
    },
    "sihlsee": {
        "names": {"de": "Sihlsee", "en": "Lake Sihl", "fr": "Lac de Sihl", "it": "Lago di Sihl"},
        "latitude": 47.148, "longitude": 8.782, "elevation": 889.0,
        "area": 11.3, "max_depth": 22.0, "depth": 1.0,
    },
    "sils": {
        "names": {"de": "Silsersee", "en": "Lake Sils", "fr": "Lac de Sils", "it": "Lago di Sils"},
        "latitude": 46.423, "longitude": 9.739, "elevation": 1797.0,
        "area": 4.1, "max_depth": 71.0, "depth": 1.0,
    },
    "silvaplana": {
        "names": {"de": "Silvaplanersee", "en": "Lake Silvaplana", "fr": "Lac de Silvaplana", "it": "Lago di Silvaplana"},
        "latitude": 46.449, "longitude": 9.792, "elevation": 1791.0,
        "area": 2.7, "max_depth": 77.0, "depth": 1.0,
    },
    "stmoritz": {
        "names": {"de": "St. Moritzersee", "en": "Lake St Moritz", "fr": "Lac de Saint-Moritz", "it": "Lago di Sankt Moritz"},
        "latitude": 46.495, "longitude": 9.845, "elevation": 1768.0,
        "area": 0.78, "max_depth": 44, "depth": 1.0,
    },
    "thun": {
        "names": {"de": "Thunersee", "en": "Lake Thun", "fr": "Lac de Thoune", "it": "Lago di Thun"},
        "latitude": 46.682, "longitude": 7.733, "elevation": 558.0,
        "area": 48.3, "max_depth": 217.0, "depth": 1.0,
    },
    "zug": {
        "names": {"de": "Zugersee", "en": "Lake Zug", "fr": "Lac de Zoug", "it": "Lago di Zugo"},
        "latitude": 47.098, "longitude": 8.492, "elevation": 417.0,
        "area": 38.3, "max_depth": 197.0, "depth": 1.0,
    },
    "lowerzurich": {
        "names": {"de": "Zürichsee (Untersee)", "en": "Lake Zurich (lower lake)", "fr": "Lac de Zurich (lac inférieur)", "it": "Lago di Zurigo (bacino inferiore)"},
        "latitude": 47.24, "longitude": 8.68, "elevation": 406,
        "area": 89, "max_depth": 136, "depth": 1.0,
    },
    "upperzurich": {
        "names": {"de": "Zürichsee (Obersee)", "en": "Lake Zurich (upper lake)", "fr": "Lac de Zurich (lac supérieur)", "it": "Lago di Zurigo (bacino superiore)"},
        "latitude": 47.24, "longitude": 8.68, "elevation": 406,
        "area": 89, "max_depth": 136, "depth": 1.0,
    },
    "lenkerseeli": {
        "names": {"de": "Lenkerseeli", "en": "Lenkerseeli", "fr": "Lenkerseeli", "it": "Lenkerseeli"},
        "latitude": 46.449, "longitude": 7.442, "elevation": 1065,
        "area": 0.02, "max_depth": 2.2, "depth": 0.1,
    },
    "lobsigensee": {
        "names": {"de": "Lobsigensee", "en": "Lobsigensee", "fr": "Lobsigensee", "it": "Lobsigensee"},
        "latitude": 47.031, "longitude": 7.298, "elevation": 514.2,
        "area": 0.0173, "max_depth": 2.5, "depth": 0.1,
    },
    "lutzelsee": {
        "names": {"de": "Lützelsee", "en": "Lützelsee", "fr": "Lützelsee", "it": "Lützelsee"},
        "latitude": 47.26, "longitude": 8.773, "elevation": 500.0,
        "area": 0.128, "max_depth": 6.2, "depth": 0.25,
    },
    "mauensee": {
        "names": {"de": "Mauensee", "en": "Mauensee", "fr": "Mauensee", "it": "Mauensee"},
        "latitude": 47.171, "longitude": 8.075, "elevation": 504.0,
        "area": 0.55, "max_depth": 9.0, "depth": 0.25,
    },
    "mettmenhaslisee": {
        "names": {"de": "Mettmenhaslisee", "en": "Mettmenhaslisee", "fr": "Mettmenhaslisee", "it": "Mettmenhaslisee"},
        "latitude": 47.474, "longitude": 8.492, "elevation": 417.9,
        "area": 0.0251, "max_depth": 12.5, "depth": 0.5,
    },
    "moossee": {
        "names": {"de": "Moossee", "en": "Moossee", "fr": "Moossee", "it": "Moossee"},
        "latitude": 47.022, "longitude": 7.48, "elevation": 521.0,
        "area": 0.303, "max_depth": 21.1, "depth": 1.0,
    },
    "marwilermoos": {
        "names": {"de": "Märwiler Moos", "en": "Märwiler Moos", "fr": "Märwiler Moos", "it": "Märwiler Moos"},
        "latitude": 47.539, "longitude": 9.075, "elevation": 500.1,
        "area": 0.028, "max_depth": 2.0, "depth": 0.1,
    },
    "nussbommersee": {
        "names": {"de": "Nussbommersee", "en": "Nussbommersee", "fr": "Nussbommersee", "it": "Nussbommersee"},
        "latitude": 47.615, "longitude": 8.814, "elevation": 434.2,
        "area": 0.25, "max_depth": 7.9, "depth": 0.25,
    },
    "obererbommerweiher": {
        "names": {"de": "Oberer Bommerweiher", "en": "Oberer Bommerweiher", "fr": "Oberer Bommerweiher", "it": "Oberer Bommerweiher"},
        "latitude": 47.618, "longitude": 9.156, "elevation": 528.8,
        "area": 0.092, "max_depth": 2.5, "depth": 0.1,
    },
    "oberesbanzlauiseeli": {
        "names": {"de": "Oberes Bänzlauiseeli", "en": "Oberes Bänzlauiseeli", "fr": "Oberes Bänzlauiseeli", "it": "Oberes Bänzlauiseeli"},
        "latitude": 46.693, "longitude": 8.286, "elevation": 2216.0,
        "area": 0.014, "max_depth": 7.2, "depth": 0.25,
    },
    "rotsee": {
        "names": {"de": "Rotsee", "en": "Rotsee", "fr": "Rotsee", "it": "Rotsee"},
        "latitude": 47.07, "longitude": 8.316, "elevation": 419.0,
        "area": 0.468, "max_depth": 16.0, "depth": 0.5,
    },
    "seeweidsee": {
        "names": {"de": "Seeweidsee", "en": "Seeweidsee", "fr": "Seeweidsee", "it": "Seeweidsee"},
        "latitude": 47.257, "longitude": 8.746, "elevation": 550.1,
        "area": 0.0116, "max_depth": 5.3, "depth": 0.25,
    },
    "soppensee": {
        "names": {"de": "Soppensee", "en": "Soppensee", "fr": "Soppensee", "it": "Soppensee"},
        "latitude": 47.091, "longitude": 8.081, "elevation": 596.0,
        "area": 0.2499, "max_depth": 27.0, "depth": 1.0,
    },
    "stockseewli": {
        "names": {"de": "Stockseewli", "en": "Stockseewli", "fr": "Stockseewli", "it": "Stockseewli"},
        "latitude": 46.6, "longitude": 8.325, "elevation": 1620.0,
        "area": 0.0028, "max_depth": 2.0, "depth": 0.1,
    },
    "turlersee": {
        "names": {"de": "Türlersee", "en": "Türlersee", "fr": "Türlersee", "it": "Türlersee"},
        "latitude": 47.27, "longitude": 8.5, "elevation": 643.0,
        "area": 0.499, "max_depth": 22.1, "depth": 1.0,
    },
    "uebeschisee": {
        "names": {"de": "Uebeschisee", "en": "Uebeschisee", "fr": "Uebeschisee", "it": "Uebeschisee"},
        "latitude": 46.734, "longitude": 7.565, "elevation": 641.0,
        "area": 0.142, "max_depth": 14.7, "depth": 0.5,
    },
    "untererchatzensee": {
        "names": {"de": "Unterer Chatzensee", "en": "Unterer Chatzensee", "fr": "Unterer Chatzensee", "it": "Unterer Chatzensee"},
        "latitude": 47.431, "longitude": 8.489, "elevation": 439.1,
        "area": 0.192, "max_depth": 7.7, "depth": 0.25,
    },
    "vagoweiher": {
        "names": {"de": "Vago Weiher", "en": "Vago Weiher", "fr": "Vago Weiher", "it": "Vago Weiher"},
        "latitude": 47.586, "longitude": 9.029, "elevation": 407.9,
        "area": 0.025, "max_depth": 10.0, "depth": 0.25,
    },
    "walensee": {
        "names": {"de": "Walensee", "en": "Walensee", "fr": "Lac de Walenstadt", "it": "Lago di Walenstadt"},
        "latitude": 47.123, "longitude": 9.223, "elevation": 419.0,
        "area": 24.2, "max_depth": 151.0, "depth": 1.0,
    },
    "wilemersee": {
        "names": {"de": "Wilemersee", "en": "Wilemersee", "fr": "Wilemersee", "it": "Wilemersee"},
        "latitude": 47.6, "longitude": 8.799, "elevation": 504.4,
        "area": 0.01, "max_depth": 7.0, "depth": 0.25,
    },
    "wistererweiher": {
        "names": {"de": "Wisterer Weiher", "en": "Wisterer Weiher", "fr": "Wisterer Weiher", "it": "Wisterer Weiher"},
        "latitude": 47.582, "longitude": 9.055, "elevation": 410.5,
        "area": 0.025, "max_depth": 14.0, "depth": 0.5,
    },
}
