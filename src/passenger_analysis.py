class PassengerStressCalculator:
    def __init__(self):
        self.tiers = {
            'LOW': (0, 30),
            'MEDIUM': (31, 60),
            'HIGH': (61, 80),
            'CRITICAL': (81, 1000)
        }
        
    def calculate_stress(self, delay_minutes, flight_class='Economy', has_connection=False):
        """
        Calculate stress score (0-100) based on delay and passenger context.
        """
        score = delay_minutes * 0.5  # Base: 1 point per 2 mins delay
        
        # Class Multipliers
        multipliers = {'Economy': 1.2, 'Business': 0.8, 'First': 0.6}
        score *= multipliers.get(flight_class, 1.0)
        
        # Connection Anxiety
        if has_connection:
            score *= 1.5
            
        return min(int(score), 100)

    def get_tier(self, score):
        for tier, (low, high) in self.tiers.items():
            if low <= score <= high:
                return tier
        return 'CRITICAL'

    def get_recommendation(self, tier):
        recs = {
            'LOW': "Relax. Grab a coffee.",
            'MEDIUM': "Monitor status. Stay near gate.",
            'HIGH': "Look for alternative flights.",
            'CRITICAL': "IMMEDIATE REBOOKING REQUIRED."
        }
        return recs.get(tier, "Contact staff.")

if __name__ == "__main__":
    calc = PassengerStressCalculator()
    print("Testing Passenger Stress Module...")
    print(f"Delay 15m (Biz): Score={calc.calculate_stress(15, 'Business')}")
    print(f"Delay 120m (Eco+Conn): Score={calc.calculate_stress(120, 'Economy', True)}")
