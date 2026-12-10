from machine import Pin, ADC, PWM
import time

# --- Configuration ---
INTERVALLE_MS = 500      # délai entre deux mesures (ms)
NB_MESURES = 20          # moyenne pour lisser le bruit de l'ADC
SEUIL_VITESSE = 0.50     # °C/s en dessous duquel on ne vibre pas
VITESSE_MAX = 2.00       # °C/s correspondant à la vibration maximale
GAMMA = -0,5		   # Facteur per
PUISSANCE_MIN = 80       # vibration minimale (0-255)
PUISSANCE_MAX = 255      # vibration maximale (0-255)

# --- Broches ---
capteur = ADC(Pin(2))              # TMP36 sur D0 (GPIO2)
capteur.atten(ADC.ATTN_11DB)       # plage de mesure jusqu'à ~3,1 V
moteur = PWM(Pin(3), freq=1000)    # module vibrant sur D2 (GPIO4)
moteur.duty_u16(0)

def regler_moteur(puissance):
    """puissance de 0 à 255, convertie en 16 bits pour le PWM"""
    moteur.duty_u16(puissance * 257)

def lire_temperature():
    total = 0
    for _ in range(NB_MESURES):
        total += capteur.read_uv()
        time.sleep_ms(5)
    tension = (total / NB_MESURES) / 1_000_000    # en volts
    return (tension - 0.5) * 100                  # TMP36 : 0,5 V à 0 °C, 10 mV/°C

def mapper(x, in_min, in_max, out_min, out_max):
    return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

# --- Première mesure ---
temp_precedente = lire_temperature()
temps_precedent = time.ticks_ms()
print("Therm'Alert démarré")

# --- Boucle principale ---
while True:
    temps_actuel = time.ticks_ms()

    if time.ticks_diff(temps_actuel, temps_precedent) >= INTERVALLE_MS:
        temp = lire_temperature()

        # Capteur déconnecté : on ignore la mesure et on coupe le moteur
     #   if temp < -20:
       #     print("Capteur déconnecté ?")
       #     regler_moteur(0)
       #     temp_precedente = temp
       #     temps_precedent = temps_actuel
      #      time.sleep_ms(100)
       #     continue

        # Si la mesure précédente était invalide, on repart d'une référence propre
      #  if temp_precedente < -20:
      #      temp_precedente = temp

        delta_temps = time.ticks_diff(temps_actuel, temps_precedent) / 1000
        vitesse = (temp - temp_precedente) / delta_temps    # °C/s
        vitesse_abs = abs(vitesse)

        print("Température : {:.1f} °C | Variation : {:.2f} °C/s".format(temp, vitesse))

        if vitesse_abs <= SEUIL_VITESSE:
            # Température stable : pas de vibration
            regler_moteur(0)
        else:
            # Plus ça varie vite, plus le moteur vibre fort
            puissance = int(mapper(vitesse_abs, SEUIL_VITESSE, VITESSE_MAX,
                                   PUISSANCE_MIN, PUISSANCE_MAX))
            puissance = max(PUISSANCE_MIN, min(PUISSANCE_MAX, puissance))
            regler_moteur(puissance)

            sens = "HAUSSE" if vitesse > 0 else "BAISSE"
            print("ALERTE ! {} {:.2f} °C/s | Vibration : {}".format(sens, vitesse_abs, puissance))

        temp_precedente = temp
        temps_precedent = temps_actuel
