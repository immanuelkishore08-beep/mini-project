"""
notifications.py
Handles personalized SMS and Email notifications based on passenger stress/impact.
"""

class NotificationManager:
    """Manages drafts and simulates sending notifications"""
    
    def __init__(self):
        # Templates for different stress tiers
        self.templates = {
            'LOW': {
                'sms': "Flight {flight_id} is slightly delayed ({delay_minutes} mins). Relax and enjoy a coffee.",
                'email_subject': "Flight {flight_id} Update: Minor Delay",
                'email_body': "Dear {passenger_name}, flight {flight_id} has a minor delay of {delay_minutes} minutes. No action needed."
            },
            'MEDIUM': {
                'sms': "Flight {flight_id} delayed by {delay_minutes} mins. Please monitor status closely.",
                'email_subject': "Flight {flight_id} Status Change",
                'email_body': "Dear {passenger_name}, flight {flight_id} is delayed ({delay_minutes} mins). Please stay near the gate for updates."
            },
            'HIGH': {
                'sms': "Flight {flight_id} significantly delayed. We suggest checking alternative options via app.",
                'email_subject': "Flight {flight_id} Disruption Alert",
                'email_body': "Dear {passenger_name}, flight {flight_id} is delayed {delay_minutes} mins. We recommend looking for alternatives."
            },
            'CRITICAL': {
                'sms': "URGENT: {passenger_name}, flight {flight_id} assumes missed connection. Rebooking proposed: {alternative_route}",
                'email_subject': "URGENT: Flight {flight_id} Critical Impact",
                'email_body': "Dear {passenger_name}, due to a {delay_minutes} min delay, you will miss your connection. We have proposed a new itinerary: {alternative_route}."
            }
        }

    def send_notifications(self, passenger_data, delay_minutes, stress_tier, alternative_routes=None):
        """
        Sends simulated notifications based on tier.
        passenger_data: dict with 'name', 'phone', 'email', 'flight_id'
        """
        print(f"\n--- [NOTIFICATION SYSTEM] Processing for {passenger_data['name']} (Tier: {stress_tier}) ---")
        
        # Select Template
        template_tier = stress_tier if stress_tier in self.templates else 'LOW'
        template = self.templates.get(template_tier)
        
        # Format Data
        route_str = "No alternatives found"
        if alternative_routes and len(alternative_routes) > 0:
            # Format top route
            r = alternative_routes[0]
            if isinstance(r, dict):
                route_str = f"{r.get('mode', 'Alt Route')} ({r.get('stops', '?')} stops)"
            else:
                route_str = str(r)
            
        context = {
            'passenger_name': passenger_data['name'],
            'flight_id': passenger_data['flight_id'],
            'delay_minutes': delay_minutes,
            'alternative_route': route_str
        }
        
        # Simulated Send
        try:
            # SMS
            if 'sms' in template:
                sms_content = template['sms'].format(**context)
                print(f"[SMS to {passenger_data['phone']}]: {sms_content}")
            
            # Email
            if 'email_subject' in template:
                email_subj = template['email_subject'].format(**context)
                print(f"[EMAIL to {passenger_data['email']}] Subject: {email_subj}")
            
            return True
        except Exception as e:
            print(f"Error formatting notification: {e}")
            return False

if __name__ == "__main__":
    nm = NotificationManager()
    passenger = {'name': "John Doe", 'phone': "+15550199", 'email': "john@example.com", 'flight_id': "UA123"}
    
    # Test Cases
    nm.send_notifications(passenger, 15, 'LOW')
    nm.send_notifications(passenger, 45, 'MEDIUM')
    nm.send_notifications(passenger, 130, 'CRITICAL', alternative_routes=[{'mode': 'Direct Flight', 'stops': 0}])

