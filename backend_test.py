import requests
import sys
import json
from datetime import datetime

class KufarAPITester:
    def __init__(self, base_url="https://e109852c-a775-4aab-b00b-214699ff5382.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.created_listings = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if method == 'GET' and 'listings' in endpoint:
                        print(f"   Found {len(response_data)} listings")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Response text: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root endpoint"""
        return self.run_test("Root endpoint", "GET", "", 200)

    def test_get_categories(self):
        """Test getting categories"""
        success, response = self.run_test("Get categories", "GET", "api/categories", 200)
        if success and response:
            print(f"   Categories found: {list(response.keys())}")
            return response
        return {}

    def test_get_cities(self):
        """Test getting cities"""
        success, response = self.run_test("Get cities", "GET", "api/cities", 200)
        if success:
            print(f"   Cities found: {len(response)} cities")
        return success

    def test_get_stats(self):
        """Test getting statistics"""
        return self.run_test("Get statistics", "GET", "api/stats", 200)

    def test_create_listing_iphone(self):
        """Create iPhone listing as specified in the request"""
        listing_data = {
            "title": "Продам iPhone 15 Pro Max",
            "description": "Телефон в идеальном состоянии, без царапин. 256GB памяти, все документы.",
            "price": 1800,
            "category": "товары",
            "subcategory": "электроника",
            "city": "Минск",
            "seller_name": "Алексей",
            "phone": "+375 29 111-22-33",
            "email": "alex@example.com"
        }
        
        success, response = self.run_test(
            "Create iPhone listing",
            "POST",
            "api/listings",
            200,
            data=listing_data
        )
        
        if success and 'id' in response:
            self.created_listings.append(response['id'])
            print(f"   Created listing ID: {response['id']}")
            return response['id']
        return None

    def test_create_listing_apartment(self):
        """Create apartment listing as specified in the request"""
        listing_data = {
            "title": "Сдам квартиру 2-комнатную",
            "description": "Уютная 2-комнатная квартира в центре города. Все удобства.",
            "price": 600,
            "category": "недвижимость",
            "subcategory": "аренда квартир",
            "city": "Гомель",
            "seller_name": "Мария",
            "phone": "+375 29 222-33-44",
            "email": "maria@example.com"
        }
        
        success, response = self.run_test(
            "Create apartment listing",
            "POST",
            "api/listings",
            200,
            data=listing_data
        )
        
        if success and 'id' in response:
            self.created_listings.append(response['id'])
            print(f"   Created listing ID: {response['id']}")
            return response['id']
        return None

    def test_get_listing_by_id(self, listing_id):
        """Get specific listing by ID"""
        success, response = self.run_test(
            f"Get listing {listing_id}",
            "GET",
            f"api/listings/{listing_id}",
            200
        )
        if success:
            print(f"   Title: {response.get('title', 'N/A')}")
            print(f"   Views: {response.get('views', 0)}")
        return success

    def test_get_all_listings(self):
        """Get all listings"""
        return self.run_test("Get all listings", "GET", "api/listings", 200)

    def test_search_listings(self):
        """Test search functionality"""
        # Search for iPhone
        success1, response1 = self.run_test(
            "Search for 'iPhone'",
            "GET",
            "api/listings",
            200,
            params={"search": "iPhone"}
        )
        
        # Search by category
        success2, response2 = self.run_test(
            "Filter by category 'товары'",
            "GET",
            "api/listings",
            200,
            params={"category": "товары"}
        )
        
        # Search by city
        success3, response3 = self.run_test(
            "Filter by city 'Минск'",
            "GET",
            "api/listings",
            200,
            params={"city": "Минск"}
        )
        
        # Price range filter
        success4, response4 = self.run_test(
            "Filter by price range 500-2000",
            "GET",
            "api/listings",
            200,
            params={"min_price": 500, "max_price": 2000}
        )
        
        return all([success1, success2, success3, success4])

    def test_invalid_category(self):
        """Test creating listing with invalid category"""
        invalid_listing = {
            "title": "Test listing",
            "description": "Test description",
            "price": 100,
            "category": "invalid_category",
            "city": "Test City",
            "seller_name": "Test User"
        }
        
        return self.run_test(
            "Create listing with invalid category",
            "POST",
            "api/listings",
            400,
            data=invalid_listing
        )

    def test_missing_required_fields(self):
        """Test creating listing with missing required fields"""
        incomplete_listing = {
            "title": "Test listing",
            # Missing description, category, city, seller_name
        }
        
        return self.run_test(
            "Create listing with missing fields",
            "POST",
            "api/listings",
            422,  # Validation error
            data=incomplete_listing
        )

def main():
    print("🚀 Starting Kufar API Testing...")
    print("=" * 50)
    
    tester = KufarAPITester()
    
    # Test basic endpoints
    print("\n📋 Testing Basic Endpoints:")
    tester.test_root_endpoint()
    categories = tester.test_get_categories()
    tester.test_get_cities()
    tester.test_get_stats()
    
    # Test listing creation
    print("\n📝 Testing Listing Creation:")
    iphone_id = tester.test_create_listing_iphone()
    apartment_id = tester.test_create_listing_apartment()
    
    # Test listing retrieval
    print("\n📖 Testing Listing Retrieval:")
    tester.test_get_all_listings()
    
    if iphone_id:
        tester.test_get_listing_by_id(iphone_id)
    if apartment_id:
        tester.test_get_listing_by_id(apartment_id)
    
    # Test search and filtering
    print("\n🔍 Testing Search and Filtering:")
    tester.test_search_listings()
    
    # Test error handling
    print("\n❌ Testing Error Handling:")
    tester.test_invalid_category()
    tester.test_missing_required_fields()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results:")
    print(f"   Tests run: {tester.tests_run}")
    print(f"   Tests passed: {tester.tests_passed}")
    print(f"   Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.created_listings:
        print(f"   Created listings: {tester.created_listings}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())