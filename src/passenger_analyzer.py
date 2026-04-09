
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class PassengerAnalyzer:
    """Analyze passenger impact and calculate stress scores"""
    
    def __init__(self):
        self.stress_tiers = {
            'CRITICAL': (86, 100),
            'HIGH': (61, 85),
            'MEDIUM': (31, 60),
            'LOW': (0, 30)
        }
    
    def calculate_stress_score(self, passenger_data):
        """
        Calculate stress score (0-100) for a passenger
        
        Parameters:
        -----------
        passenger_data : dict
            Dictionary with passenger information:
            - delay_minutes: int
            - will_miss_connection: bool
            - has_children: bool
            - is_elderly: bool
            - special_needs: bool
            - departure_hour: int (0-23)
            - alternative_flights: int
            - is_international: bool
        
        Returns:
        --------
        int : Stress score (0-100)
        """
        
        score = 0
        
        # Factor 1: Delay Duration (0-30 points)
        delay = passenger_data.get('delay_minutes', 0)
        if delay > 300:  # 5+ hours
            score += 30
        elif delay > 180:  # 3-5 hours
            score += 25
        elif delay > 120:  # 2-3 hours
            score += 20
        elif delay > 60:  # 1-2 hours
            score += 15
        else:
            score += min(delay / 4, 15)  # Scale up to 15 points
        
        # Factor 2: Connection Risk (0-25 points)
        if passenger_data.get('will_miss_connection', False):
            score += 25
        elif passenger_data.get('has_connection', False):
            score += 10  # Has connection but won't miss it
        
        # Factor 3: Passenger Vulnerability (0-20 points)
        if passenger_data.get('has_children', False):
            score += 10
        if passenger_data.get('is_elderly', False):
            score += 10
        if passenger_data.get('special_needs', False):
            score += 15
        if passenger_data.get('unaccompanied_minor', False):
            score += 20
        
        # Cap vulnerability at 20
        score = min(score, 30 + 25 + 20)
        
        # Factor 4: Time of Day Risk (0-15 points)
        hour = passenger_data.get('departure_hour', 12)
        if 0 <= hour <= 5 or 22 <= hour <= 23:  # Late night/early morning
            score += 15
        elif 18 <= hour <= 21:  # Evening
            score += 10
        elif 5 <= hour <= 8:  # Early morning
            score += 5
        
        # Factor 5: Alternatives Available (0-10 points)
        alternatives = passenger_data.get('alternative_flights', 3)
        if alternatives == 0:
            score += 10
        elif alternatives <= 2:
            score += 7
        elif alternatives <= 5:
            score += 3
        
        # Bonus stress factors
        if passenger_data.get('is_international', False):
            score += 5  # International travel adds stress
        
        if passenger_data.get('first_time_flyer', False):
            score += 5
        
        # Cap at 100
        return min(100, int(score))
    
    def assign_tier(self, stress_score):
        """Assign passenger to assistance tier based on stress score"""
        for tier, (min_score, max_score) in self.stress_tiers.items():
            if min_score <= stress_score <= max_score:
                return tier
        return 'LOW'
    
    def analyze_passengers(self, passengers_df, delay_predictions):
        """
        Analyze all passengers and assign stress scores and tiers
        
        Parameters:
        -----------
        passengers_df : DataFrame
            Passenger information
        delay_predictions : dict
            Flight delay predictions {flight_id: delay_info}
        
        Returns:
        --------
        DataFrame with stress scores and tiers added
        """
        
        results = passengers_df.copy()
        
        # Calculate stress score for each passenger
        stress_scores = []
        tiers = []
        
        for idx, passenger in results.iterrows():
            # Get delay info for this passenger's flight
            flight_id = passenger.get('flight_id', '')
            delay_info = delay_predictions.get(flight_id, {})
            
            # Build passenger data dict
            passenger_data = {
                'delay_minutes': delay_info.get('predicted_delay_minutes', 0),
                'will_miss_connection': passenger.get('will_miss_connection', False),
                'has_connection': passenger.get('has_connection', False),
                'has_children': passenger.get('traveling_with_children', False),
                'is_elderly': passenger.get('age', 30) >= 65,
                'special_needs': passenger.get('special_assistance', False),
                'unaccompanied_minor': passenger.get('unaccompanied_minor', False),
                'departure_hour': int(passenger.get('scheduled_departure', 1200) / 100),
                'alternative_flights': delay_info.get('alternative_flights_available', 3),
                'is_international': passenger.get('is_international', False),
                'first_time_flyer': passenger.get('first_time_flyer', False)
            }
            
            # Calculate score and tier
            score = self.calculate_stress_score(passenger_data)
            tier = self.assign_tier(score)
            
            stress_scores.append(score)
            tiers.append(tier)
        
        results['stress_score'] = stress_scores
        results['assistance_tier'] = tiers
        
        return results
    
    def get_tier_summary(self, analyzed_passengers):
        """Get summary statistics by tier"""
        summary = analyzed_passengers.groupby('assistance_tier').agg({
            'passenger_id': 'count',
            'stress_score': 'mean'
        }).reset_index()
        
        summary.columns = ['tier', 'passenger_count', 'avg_stress_score']
        
        # Add tier order for sorting
        tier_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
        summary['order'] = summary['tier'].map(tier_order)
        summary = summary.sort_values('order').drop('order', axis=1)
        
        return summary
    
    def get_recommendations(self, tier):
        """Get recommended actions for each tier"""
        recommendations = {
            'CRITICAL': {
                'priority': 1,
                'actions': [
                    'Immediate staff assistance',
                    'Automatic rebooking on next available flight',
                    'Hotel accommodation if overnight',
                    'Personal phone call from airline',
                    'Lounge access',
                    'Priority check-in for rebooked flight',
                    'Meal vouchers ($50)',
                    'Ground transportation arranged',
                    'Baggage priority handling'
                ],
                'notification': 'Urgent SMS + detailed email with all arrangements',
                'staff_deployment': 'Dedicated staff member assigned'
            },
            'HIGH': {
                'priority': 2,
                'actions': [
                    'Priority rebooking queue',
                    'Hotel voucher if needed',
                    'Meal vouchers ($30)',
                    'Lounge access or comfortable seating area',
                    'Staff check-in every 30 minutes',
                    'Alternative flight options presented',
                    'Fast-track through rebooking desk'
                ],
                'notification': 'Priority SMS + email with options',
                'staff_deployment': 'Regular staff check-ins'
            },
            'MEDIUM': {
                'priority': 3,
                'actions': [
                    'Standard rebooking options',
                    'Meal vouchers ($15)',
                    'Access to charging stations',
                    'Water and snacks available',
                    'Information updates on screens',
                    'Self-service kiosks available'
                ],
                'notification': 'Standard SMS + email update',
                'staff_deployment': 'General staff available at desk'
            },
            'LOW': {
                'priority': 4,
                'actions': [
                    'Standard information updates',
                    'Access to airport amenities',
                    'Self-service rebooking if needed',
                    'Basic comfort (seating, WiFi)'
                ],
                'notification': 'Simple SMS update',
                'staff_deployment': 'Standard service desk'
            }
        }
        
        return recommendations.get(tier, recommendations['LOW'])


# Test function
if __name__ == "__main__":
    analyzer = PassengerAnalyzer()
    
    # Test case 1: Critical passenger
    critical_passenger = {
        'delay_minutes': 180,
        'will_miss_connection': True,
        'has_children': True,
        'is_elderly': False,
        'special_needs': False,
        'departure_hour': 23,
        'alternative_flights': 1,
        'is_international': True
    }
    
    score = analyzer.calculate_stress_score(critical_passenger)
    tier = analyzer.assign_tier(score)
    
    print("TEST CASE 1: Family with children, missing connection, night flight")
    print(f"Stress Score: {score}/100")
    print(f"Tier: {tier}")
    print(f"Recommendations: {analyzer.get_recommendations(tier)['actions']}")
    
    print("\n" + "="*70 + "\n")
    
    # Test case 2: Low stress passenger
    low_passenger = {
        'delay_minutes': 30,
        'will_miss_connection': False,
        'has_children': False,
        'is_elderly': False,
        'special_needs': False,
        'departure_hour': 14,
        'alternative_flights': 5,
        'is_international': False
    }
    
    score = analyzer.calculate_stress_score(low_passenger)
    tier = analyzer.assign_tier(score)
    
    print("TEST CASE 2: Solo traveler, short delay, afternoon")
    print(f"Stress Score: {score}/100")
    print(f"Tier: {tier}")
    print(f"Recommendations: {analyzer.get_recommendations(tier)['actions']}")
