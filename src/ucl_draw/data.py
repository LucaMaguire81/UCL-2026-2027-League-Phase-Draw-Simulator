"""Hardcoded data for the 2026/27 UEFA Champions League league phase.

The 36 clubs, their pots and their UEFA club coefficients match the official
draw held on 27 August 2026. The coefficients are the values UEFA published on
the night of the draw and were cross-checked against several sources.
"""

from __future__ import annotations

from .models import Team

# Country codes used in the data, mapped to their full names.
ASSOCIATIONS: dict[str, str] = {
    "AUT": "Austria",
    "AZE": "Azerbaijan",
    "BEL": "Belgium",
    "CZE": "Czechia",
    "ENG": "England",
    "ESP": "Spain",
    "FRA": "France",
    "GER": "Germany",
    "GRE": "Greece",
    "ITA": "Italy",
    "NED": "Netherlands",
    "NOR": "Norway",
    "POR": "Portugal",
    "SVK": "Slovakia",
    "TUR": "Türkiye",
    "UKR": "Ukraine",
}

TEAMS: tuple[Team, ...] = (
    # Pot 1
    Team("Paris Saint-Germain", "PSG", "FRA", 1, 132.000),
    Team("Bayern Munich", "Bayern", "GER", 1, 147.500),
    Team("Real Madrid", "Real Madrid", "ESP", 1, 144.500),
    Team("Liverpool", "Liverpool", "ENG", 1, 130.000),
    Team("Inter Milan", "Inter", "ITA", 1, 127.000),
    Team("Manchester City", "Man City", "ENG", 1, 125.500),
    Team("Arsenal", "Arsenal", "ENG", 1, 119.000),
    Team("Barcelona", "Barcelona", "ESP", 1, 113.250),
    Team("Atlético Madrid", "Atlético", "ESP", 1, 104.750),
    # Pot 2
    Team("Borussia Dortmund", "Dortmund", "GER", 2, 100.750),
    Team("Roma", "Roma", "ITA", 2, 97.750),
    Team("Sporting CP", "Sporting", "POR", 2, 84.000),
    Team("Aston Villa", "Aston Villa", "ENG", 2, 83.000),
    Team("Porto", "Porto", "POR", 2, 80.750),
    Team("Manchester United", "Man United", "ENG", 2, 76.500),
    Team("Club Brugge", "Club Brugge", "BEL", 2, 75.250),
    Team("Real Betis", "Real Betis", "ESP", 2, 74.500),
    Team("PSV Eindhoven", "PSV", "NED", 2, 71.250),
    # Pot 3
    Team("Feyenoord", "Feyenoord", "NED", 3, 71.000),
    Team("Lille", "Lille", "FRA", 3, 68.750),
    Team("Bodø/Glimt", "Bodø/Glimt", "NOR", 3, 64.000),
    Team("Napoli", "Napoli", "ITA", 3, 63.000),
    Team("RB Leipzig", "RB Leipzig", "GER", 3, 61.000),
    Team("Villarreal", "Villarreal", "ESP", 3, 59.000),
    Team("Fenerbahçe", "Fenerbahçe", "TUR", 3, 57.750),
    Team("Shakhtar Donetsk", "Shakhtar", "UKR", 3, 56.250),
    Team("Galatasaray", "Galatasaray", "TUR", 3, 53.500),
    # Pot 4
    Team("Slavia Prague", "Slavia Prague", "CZE", 4, 44.000),
    Team("Slovan Bratislava", "Slovan Bratislava", "SVK", 4, 36.000),
    Team("VfB Stuttgart", "VfB Stuttgart", "GER", 4, 27.500),
    Team("AEK Athens", "AEK Athens", "GRE", 4, 24.000),
    Team("LASK", "LASK", "AUT", 4, 21.000),
    Team("Como", "Como", "ITA", 4, 19.989),
    Team("Lens", "Lens", "FRA", 4, 16.699),
    Team("Viking", "Viking", "NOR", 4, 8.247),
    Team("Sabah", "Sabah", "AZE", 4, 6.000),
)
