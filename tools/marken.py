"""Marke eines Geräts für den Filter der Ranglisten. Grundlage ist der volle Anzeigename, nicht das Datenfeld n."""
MEHR = {"iPhone": "Apple", "iPad": "Apple", "MacBook": "Apple", "AirPods": "Apple", "Powerbeats": "Beats", "Galaxy": "Samsung",
        "Surface": "Microsoft", "Bowers": "Bowers & Wilkins", "Bang": "Bang & Olufsen", "OM": "OM System", "Asus/Microsoft": "Asus",
        "OnePlus/Oppo": "OnePlus", "Turtle": "Turtle Beach", "Monitor": "Monitor Audio", "Austrian": "Austrian Audio", "Kiwi": "Kiwi Ears",
        "Cable": "Cable Matters", "Cambridge": "Cambridge Audio", "Adam": "Adam Audio", "Final": "Final Audio", "MEE": "MEE Audio",
        "Acoustic": "Acoustic Energy", "Audio": "Audio Pro", "Q": "Q Acoustics", "Russell": "Russell Hobbs", "Bambu": "Bambu Lab",
        "Fyne": "Fyne Audio", "be": "be quiet!", "PlayStation": "Sony", "Xbox": "Microsoft"}

def marke(voll):
    w = voll.split()[0]
    return MEHR.get(w, w)
