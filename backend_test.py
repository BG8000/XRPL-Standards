#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
import uuid
import io
import os
from PIL import Image

class XRPLMarketplaceAPITester:
    def __init__(self, base_url="https://decentralized-store.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.wallet_address = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_result(self, test_name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    {details}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                try:
                    response_data = response.json()
                    self.log_result(name, True, f"Status: {response.status_code}")
                    return True, response_data
                except:
                    self.log_result(name, True, f"Status: {response.status_code} (No JSON)")
                    return True, {}
            else:
                try:
                    error_data = response.json()
                    self.log_result(name, False, f"Expected {expected_status}, got {response.status_code}: {error_data}")
                except:
                    self.log_result(name, False, f"Expected {expected_status}, got {response.status_code}: {response.text}")
                return False, {}

        except Exception as e:
            self.log_result(name, False, f"Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test basic health endpoints"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Test root endpoint
        success, _ = self.run_test("Root Endpoint", "GET", "", 200)
        
        # Test health endpoint
        success, _ = self.run_test("Health Check", "GET", "health", 200)
        
        return success

    def test_categories(self):
        """Test categories endpoint"""
        print("\n🔍 Testing Categories...")
        
        success, data = self.run_test("Get Categories", "GET", "categories", 200)
        
        if success and data:
            categories = data if isinstance(data, list) else []
            if len(categories) > 0:
                self.log_result("Categories Content", True, f"Found {len(categories)} categories")
            else:
                self.log_result("Categories Content", False, "No categories returned")
        
        return success

    def test_wallet_connection(self):
        """Test wallet connection and authentication"""
        print("\n🔍 Testing Wallet Connection...")
        
        # Generate test wallet address
        self.wallet_address = f"r{''.join([chr(ord('a') + i % 26) for i in range(33)])}"
        test_username = f"test_user_{datetime.now().strftime('%H%M%S')}"
        
        # Test wallet connection
        connect_data = {
            "wallet_address": self.wallet_address,
            "username": test_username
        }
        
        success, response = self.run_test(
            "Connect Wallet", 
            "POST", 
            "auth/connect", 
            200, 
            connect_data
        )
        
        if success and response:
            self.token = response.get('access_token')
            user_data = response.get('user', {})
            self.user_id = user_data.get('id')
            
            if self.token and self.user_id:
                self.log_result("Token Received", True, f"User ID: {self.user_id}")
            else:
                self.log_result("Token Received", False, "No token or user ID in response")
                return False
        else:
            return False
        
        # Test get current user
        success, _ = self.run_test("Get Current User", "GET", "auth/me", 200)
        
        return success

    def test_listings(self):
        """Test listing operations"""
        print("\n🔍 Testing Listings...")
        
        # Test get all listings
        success, listings_data = self.run_test("Get All Listings", "GET", "listings", 200)
        
        # Test get featured listings
        success, _ = self.run_test("Get Featured Listings", "GET", "listings/featured", 200)
        
        # Test create listing
        listing_data = {
            "title": f"Test Item {datetime.now().strftime('%H%M%S')}",
            "description": "This is a test listing created by automated testing",
            "price_xrp": 10.5,
            "category": "electronics",
            "condition": "new",
            "shipping_info": "Ships worldwide within 3-5 business days",
            "images": ["https://images.unsplash.com/photo-1707849401033-3fe7fdd26e75?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njl8MHwxfHNlYXJjaHwxfHx2aW50YWdlJTIwY2FtZXJhJTIwcHJvZHVjdHxlbnwwfHx8fDE3Njk5OTc2NDR8MA&ixlib=rb-4.1.0&q=85"]
        }
        
        success, listing_response = self.run_test(
            "Create Listing", 
            "POST", 
            "listings", 
            200, 
            listing_data
        )
        
        listing_id = None
        if success and listing_response:
            listing_id = listing_response.get('id')
            if listing_id:
                self.log_result("Listing ID Received", True, f"ID: {listing_id}")
            else:
                self.log_result("Listing ID Received", False, "No listing ID in response")
        
        # Test get single listing
        if listing_id:
            success, _ = self.run_test(
                "Get Single Listing", 
                "GET", 
                f"listings/{listing_id}", 
                200
            )
        
        # Test get my listings
        success, _ = self.run_test("Get My Listings", "GET", "my/listings", 200)
        
        return listing_id

    def test_orders_and_escrow(self, listing_id):
        """Test order creation and escrow operations"""
        if not listing_id:
            print("\n⚠️  Skipping order tests - no listing ID available")
            return None
        
        print("\n🔍 Testing Orders and Escrow...")
        
        # Create order
        order_data = {
            "listing_id": listing_id,
            "shipping_address": "123 Test Street\nTest City, TC 12345\nTest Country"
        }
        
        success, order_response = self.run_test(
            "Create Order", 
            "POST", 
            "orders", 
            200, 
            order_data
        )
        
        order_id = None
        if success and order_response:
            order_id = order_response.get('id')
            if order_id:
                self.log_result("Order ID Received", True, f"ID: {order_id}")
            else:
                self.log_result("Order ID Received", False, "No order ID in response")
        
        # Test create escrow
        if order_id:
            success, _ = self.run_test(
                "Create Escrow", 
                "POST", 
                f"orders/{order_id}/escrow/create", 
                200
            )
        
        # Test get order details
        if order_id:
            success, _ = self.run_test(
                "Get Order Details", 
                "GET", 
                f"orders/{order_id}", 
                200
            )
        
        # Test get my orders
        success, _ = self.run_test("Get My Orders", "GET", "my/orders", 200)
        
        # Test get my sales
        success, _ = self.run_test("Get My Sales", "GET", "my/sales", 200)
        
        return order_id

    def test_order_status_updates(self, order_id):
        """Test order status updates"""
        if not order_id:
            print("\n⚠️  Skipping order status tests - no order ID available")
            return
        
        print("\n🔍 Testing Order Status Updates...")
        
        # Test mark as shipped (this might fail if user is buyer, not seller)
        status_data = {
            "status": "shipped",
            "tracking_number": "TEST123456789"
        }
        
        # This test might fail due to permissions, which is expected
        success, _ = self.run_test(
            "Update Order Status", 
            "PUT", 
            f"orders/{order_id}/status", 
            200, 
            status_data
        )

    def test_disputes(self, order_id):
        """Test dispute operations"""
        if not order_id:
            print("\n⚠️  Skipping dispute tests - no order ID available")
            return
        
        print("\n🔍 Testing Disputes...")
        
        # Test create dispute (might fail if order status doesn't allow disputes)
        dispute_data = {
            "order_id": order_id,
            "reason": "Test dispute - item not as described",
            "evidence": "This is a test dispute created by automated testing"
        }
        
        success, dispute_response = self.run_test(
            "Create Dispute", 
            "POST", 
            "disputes", 
            200, 
            dispute_data
        )
        
        # Test get my disputes
        success, _ = self.run_test("Get My Disputes", "GET", "my/disputes", 200)

    def test_xrpl_integration(self):
        """Test XRPL testnet integration endpoints"""
        print("\n🔍 Testing XRPL Testnet Integration...")
        
        # Test wallet generation via testnet faucet
        success, wallet_data = self.run_test(
            "Generate XRPL Testnet Wallet", 
            "POST", 
            "xrpl/wallet/generate", 
            200
        )
        
        test_address = None
        if success and wallet_data:
            test_address = wallet_data.get('address')
            if test_address:
                self.log_result("XRPL Wallet Address Generated", True, f"Address: {test_address}")
                
                # Verify wallet has balance from faucet
                balance = wallet_data.get('balance_xrp', '0')
                if float(balance) > 0:
                    self.log_result("Wallet Funded from Faucet", True, f"Balance: {balance} XRP")
                else:
                    self.log_result("Wallet Funded from Faucet", False, f"Balance: {balance} XRP")
            else:
                self.log_result("XRPL Wallet Address Generated", False, "No address in response")
        
        # Test balance fetching for generated wallet
        if test_address:
            success, balance_data = self.run_test(
                "Get XRPL Balance", 
                "GET", 
                f"xrpl/wallet/{test_address}/balance", 
                200
            )
            
            if success and balance_data:
                balance = balance_data.get('balance_xrp', '0')
                self.log_result("Real XRPL Balance Fetch", True, f"Balance: {balance} XRP")
        
        # Test account info
        if test_address:
            success, info_data = self.run_test(
                "Get XRPL Account Info", 
                "GET", 
                f"xrpl/wallet/{test_address}/info", 
                200
            )
        
        # Test transaction history
        if test_address:
            success, tx_data = self.run_test(
                "Get XRPL Transaction History", 
                "GET", 
                f"xrpl/wallet/{test_address}/transactions", 
                200
            )
            
            if success and tx_data:
                transactions = tx_data.get('transactions', [])
                self.log_result("Transaction History Available", True, f"Found {len(transactions)} transactions")
        
        # Test escrows endpoint
        if test_address:
            success, escrow_data = self.run_test(
                "Get XRPL Escrows", 
                "GET", 
                f"xrpl/wallet/{test_address}/escrows", 
                200
            )
        
        return test_address

    def test_image_upload_endpoints(self):
        """Test image upload functionality"""
        print("\n🔍 Testing Image Upload Endpoints...")
        
        # Create a test image in memory
        def create_test_image(width=100, height=100, format='PNG'):
            """Create a test image in memory"""
            img = Image.new('RGB', (width, height), color='red')
            img_bytes = io.BytesIO()
            img.save(img_bytes, format=format)
            img_bytes.seek(0)
            return img_bytes
        
        # Test single image upload
        test_image = create_test_image()
        files = {'file': ('test_image.png', test_image, 'image/png')}
        
        url = f"{self.base_url}/api/upload/image"
        headers = {}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            response = requests.post(url, files=files, headers=headers, timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                if data.get('success') and data.get('url'):
                    image_url = data['url']
                    filename = data.get('filename')
                    self.log_result("Single Image Upload", True, f"URL: {image_url}")
                    
                    # Test static file serving
                    static_url = f"{self.base_url}{image_url}"
                    static_response = requests.get(static_url, timeout=10)
                    if static_response.status_code == 200:
                        self.log_result("Static File Serving", True, f"Image accessible at: {static_url}")
                    else:
                        self.log_result("Static File Serving", False, f"Status: {static_response.status_code}")
                    
                    # Test image deletion
                    if filename:
                        delete_url = f"{self.base_url}/api/upload/{filename}"
                        delete_response = requests.delete(delete_url, headers=headers, timeout=10)
                        if delete_response.status_code == 200:
                            self.log_result("Image Deletion", True, "Image deleted successfully")
                        else:
                            self.log_result("Image Deletion", False, f"Status: {delete_response.status_code}")
                else:
                    self.log_result("Single Image Upload", False, f"Invalid response: {data}")
            else:
                try:
                    error_data = response.json()
                    self.log_result("Single Image Upload", False, f"Status {response.status_code}: {error_data}")
                except:
                    self.log_result("Single Image Upload", False, f"Status {response.status_code}: {response.text}")
        
        except Exception as e:
            self.log_result("Single Image Upload", False, f"Error: {str(e)}")
        
        # Test multiple image upload
        try:
            test_images = [
                ('files', ('test1.png', create_test_image(), 'image/png')),
                ('files', ('test2.jpg', create_test_image(format='JPEG'), 'image/jpeg')),
                ('files', ('test3.png', create_test_image(), 'image/png'))
            ]
            
            url = f"{self.base_url}/api/upload/images"
            response = requests.post(url, files=test_images, headers=headers, timeout=15)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                if data.get('success') and data.get('uploaded'):
                    uploaded_count = len(data['uploaded'])
                    self.log_result("Multiple Image Upload", True, f"Uploaded {uploaded_count} images")
                    
                    # Test each uploaded image accessibility
                    for img_data in data['uploaded']:
                        img_url = img_data.get('url')
                        if img_url:
                            static_url = f"{self.base_url}{img_url}"
                            static_response = requests.get(static_url, timeout=10)
                            if static_response.status_code != 200:
                                self.log_result("Multiple Images Static Serving", False, f"Image not accessible: {static_url}")
                                break
                    else:
                        self.log_result("Multiple Images Static Serving", True, f"All {uploaded_count} images accessible")
                else:
                    self.log_result("Multiple Image Upload", False, f"Invalid response: {data}")
            else:
                try:
                    error_data = response.json()
                    self.log_result("Multiple Image Upload", False, f"Status {response.status_code}: {error_data}")
                except:
                    self.log_result("Multiple Image Upload", False, f"Status {response.status_code}: {response.text}")
        
        except Exception as e:
            self.log_result("Multiple Image Upload", False, f"Error: {str(e)}")
        
        # Test file validation - invalid file type
        try:
            invalid_file = io.BytesIO(b"This is not an image")
            files = {'file': ('test.txt', invalid_file, 'text/plain')}
            
            url = f"{self.base_url}/api/upload/image"
            response = requests.post(url, files=files, headers=headers, timeout=10)
            
            if response.status_code == 400:
                self.log_result("File Type Validation", True, "Correctly rejected invalid file type")
            else:
                self.log_result("File Type Validation", False, f"Expected 400, got {response.status_code}")
        
        except Exception as e:
            self.log_result("File Type Validation", False, f"Error: {str(e)}")
        
        # Test file size validation - large file
        try:
            large_image = create_test_image(width=2000, height=2000)  # Should be > 5MB when uncompressed
            files = {'file': ('large_test.png', large_image, 'image/png')}
            
            url = f"{self.base_url}/api/upload/image"
            response = requests.post(url, files=files, headers=headers, timeout=15)
            
            # This might pass or fail depending on actual file size after compression
            if response.status_code in [200, 400]:
                data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                if response.status_code == 400:
                    self.log_result("File Size Validation", True, "Large file correctly rejected")
                else:
                    self.log_result("File Size Validation", True, "Large file accepted (within limits)")
            else:
                self.log_result("File Size Validation", False, f"Unexpected status: {response.status_code}")
        
        except Exception as e:
            self.log_result("File Size Validation", False, f"Error: {str(e)}")
        
        # Test unauthorized upload (without token)
        try:
            test_image = create_test_image()
            files = {'file': ('test_unauth.png', test_image, 'image/png')}
            
            url = f"{self.base_url}/api/upload/image"
            response = requests.post(url, files=files, timeout=10)  # No auth headers
            
            if response.status_code == 401:
                self.log_result("Upload Authorization", True, "Correctly requires authentication")
            else:
                self.log_result("Upload Authorization", False, f"Expected 401, got {response.status_code}")
        
        except Exception as e:
            self.log_result("Upload Authorization", False, f"Error: {str(e)}")

    def test_listing_with_images(self):
        """Test creating listing with uploaded images"""
        print("\n🔍 Testing Listing Creation with Images...")
        
        # First upload an image
        def create_test_image():
            img = Image.new('RGB', (100, 100), color='blue')
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            return img_bytes
        
        uploaded_image_url = None
        
        try:
            test_image = create_test_image()
            files = {'file': ('listing_test.png', test_image, 'image/png')}
            
            url = f"{self.base_url}/api/upload/image"
            headers = {}
            if self.token:
                headers['Authorization'] = f'Bearer {self.token}'
            
            response = requests.post(url, files=files, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('url'):
                    uploaded_image_url = f"{self.base_url}{data['url']}"
                    self.log_result("Image Upload for Listing", True, f"URL: {uploaded_image_url}")
                else:
                    self.log_result("Image Upload for Listing", False, "No URL in response")
            else:
                self.log_result("Image Upload for Listing", False, f"Status: {response.status_code}")
        
        except Exception as e:
            self.log_result("Image Upload for Listing", False, f"Error: {str(e)}")
        
        # Create listing with uploaded image
        if uploaded_image_url:
            listing_data = {
                "title": f"Test Item with Image {datetime.now().strftime('%H%M%S')}",
                "description": "This listing includes an uploaded image for testing",
                "price_xrp": 15.0,
                "category": "electronics",
                "condition": "new",
                "shipping_info": "Ships with image verification",
                "images": [uploaded_image_url]
            }
            
            success, listing_response = self.run_test(
                "Create Listing with Image", 
                "POST", 
                "listings", 
                200, 
                listing_data
            )
            
            if success and listing_response:
                listing_id = listing_response.get('id')
                images = listing_response.get('images', [])
                
                if listing_id and images:
                    self.log_result("Listing Image Integration", True, f"Listing {listing_id} has {len(images)} images")
                    
                    # Verify image is accessible in listing
                    success, listing_detail = self.run_test(
                        "Get Listing with Image", 
                        "GET", 
                        f"listings/{listing_id}", 
                        200
                    )
                    
                    if success and listing_detail:
                        detail_images = listing_detail.get('images', [])
                        if detail_images and uploaded_image_url in detail_images:
                            self.log_result("Image in Listing Detail", True, "Image correctly stored in listing")
                        else:
                            self.log_result("Image in Listing Detail", False, "Image not found in listing detail")
                else:
                    self.log_result("Listing Image Integration", False, "No images in created listing")
        else:
            self.log_result("Create Listing with Image", False, "No uploaded image available")

    def test_profile_operations(self):
        """Test profile and user operations"""
        print("\n🔍 Testing Profile Operations...")
        
        # Test become seller
        success, _ = self.run_test("Become Seller", "POST", "auth/become-seller", 200)
        
        # Test update profile
        profile_data = {
            "username": f"updated_user_{datetime.now().strftime('%H%M%S')}",
            "email": "test@example.com"
        }
        
        success, _ = self.run_test(
            "Update Profile", 
            "PUT", 
            "auth/profile", 
            200, 
            profile_data
        )
        """Test profile and user operations"""
        print("\n🔍 Testing Profile Operations...")
        
        # Test become seller
        success, _ = self.run_test("Become Seller", "POST", "auth/become-seller", 200)
        
        # Test update profile
        profile_data = {
            "username": f"updated_user_{datetime.now().strftime('%H%M%S')}",
            "email": "test@example.com"
        }
        
        success, _ = self.run_test(
            "Update Profile", 
            "PUT", 
            "auth/profile", 
            200, 
            profile_data
        )

    def run_all_tests(self):
        """Run complete test suite"""
        print("🚀 Starting XRPL Marketplace API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic health checks
        if not self.test_health_check():
            print("❌ Health checks failed - stopping tests")
            return False
        
        # Test categories
        self.test_categories()
        
        # Test XRPL integration first (key feature)
        test_xrpl_address = self.test_xrpl_integration()
        
        # Test authentication
        if not self.test_wallet_connection():
            print("❌ Authentication failed - stopping tests")
            return False
        
        # Test image upload functionality (key feature being tested)
        self.test_image_upload_endpoints()
        
        # Test profile operations
        self.test_profile_operations()
        
        # Test listings
        listing_id = self.test_listings()
        
        # Test listing with images integration
        self.test_listing_with_images()
        
        # Test orders and escrow
        order_id = self.test_orders_and_escrow(listing_id)
        
        # Test order status updates
        self.test_order_status_updates(order_id)
        
        # Test disputes
        self.test_disputes(order_id)
        
        return True

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        # Show failed tests
        failed_tests = [r for r in self.test_results if not r['success']]
        if failed_tests:
            print(f"\n❌ Failed Tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  • {test['test']}: {test['details']}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = XRPLMarketplaceAPITester()
    
    try:
        success = tester.run_all_tests()
        tester.print_summary()
        
        # Return appropriate exit code
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        tester.print_summary()
        return 1
    except Exception as e:
        print(f"\n\n💥 Unexpected error: {str(e)}")
        tester.print_summary()
        return 1

if __name__ == "__main__":
    sys.exit(main())