# final_fixed.py - COMPLETELY FIXED VERSION
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import uvicorn
import os
import cv2
import numpy as np
import uuid

app = FastAPI(title="AI Item Finder")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create directories
os.makedirs("item_images", exist_ok=True)
os.makedirs("search_frames", exist_ok=True)

# Simple storage
items_db = {}

# Simple HTML
HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Item Finder</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { font-family: Arial; margin: 20px; background: #f5f5f5; }
        .container { max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }
        .section { margin: 20px 0; padding: 15px; background: #f8f9fa; border-radius: 8px; }
        input, button, select { width: 100%; padding: 12px; margin: 8px 0; border: 1px solid #ddd; border-radius: 5px; }
        button { background: #007bff; color: white; border: none; cursor: pointer; }
        .result { padding: 15px; margin: 10px 0; border-radius: 5px; }
        .success { background: #d4edda; border-left: 4px solid #28a745; }
        .error { background: #f8d7da; border-left: 4px solid #dc3545; }
        .loading { background: #fff3cd; border-left: 4px solid #ffc107; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 AI Item Finder</h1>
        <p>Find your lost items using AI image recognition!</p>
        
        <div class="section">
            <h3>1. Register New Item</h3>
            <input type="text" id="itemName" placeholder="Item name (e.g., Keys, Wallet, Phone)">
            <input type="file" id="itemImage" accept="image/*">
            <button onclick="registerItem()">📸 Register Item</button>
        </div>
        
        <div class="section">
            <h3>2. Search for Item</h3>
            <select id="itemSelect">
                <option value="">-- Select item to find --</option>
            </select>
            <input type="file" id="cameraImage" accept="image/*">
            <button onclick="searchItem()">🔍 Search in Image</button>
        </div>
        
        <div id="results"></div>
    </div>

    <script>
        async function loadItems() {
            try {
                const response = await fetch('/items');
                const items = await response.json();
                const select = document.getElementById('itemSelect');
                select.innerHTML = '<option value="">-- Select item to find --</option>';
                items.forEach(item => {
                    const option = document.createElement('option');
                    option.value = item.id;
                    option.textContent = item.name + ' - ' + item.description;
                    select.appendChild(option);
                });
            } catch (error) {
                console.error('Error loading items:', error);
            }
        }

        async function registerItem() {
            const name = document.getElementById('itemName').value;
            const fileInput = document.getElementById('itemImage');
            const file = fileInput.files[0];
            
            if (!name || !file) {
                alert('Please enter item name and select an image');
                return;
            }
            
            const formData = new FormData();
            formData.append('name', name);
            formData.append('description', 'Registered via web');
            formData.append('image', file);
            
            try {
                document.getElementById('results').innerHTML = '<div class="result loading">🔄 Registering item...</div>';
                
                const response = await fetch('/register-item', {
                    method: 'POST',
                    body: formData
                });
                
                if (response.ok) {
                    const result = await response.json();
                    document.getElementById('results').innerHTML = 
                        `<div class="result success">✅ ${result.message}<br>Item ID: ${result.item_id}</div>`;
                    
                    // Clear form
                    document.getElementById('itemName').value = '';
                    fileInput.value = '';
                    
                    // Reload items list
                    loadItems();
                } else {
                    throw new Error(`Server error: ${response.status}`);
                }
            } catch (error) {
                document.getElementById('results').innerHTML = 
                    `<div class="result error">❌ Failed to register: ${error}</div>`;
            }
        }

        async function searchItem() {
            const itemId = document.getElementById('itemSelect').value;
            const fileInput = document.getElementById('cameraImage');
            const file = fileInput.files[0];
            
            if (!itemId || !file) {
                alert('Please select an item and upload a camera image');
                return;
            }
            
            const formData = new FormData();
            formData.append('item_id', itemId);
            formData.append('camera_image', file);
            
            try {
                document.getElementById('results').innerHTML = '<div class="result loading">🔄 AI is searching for your item...</div>';
                
                const response = await fetch('/search-item', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    throw new Error(`Search failed: ${response.status}`);
                }
                
                const result = await response.json();
                
                let html = '<div class="result">';
                html += '<h3>🔍 Search Results</h3>';
                
                if (result.items_found && result.items_found.length > 0) {
                    html += '<div class="success">';
                    html += '✅ <strong>ITEM FOUND!</strong><br>';
                    html += `Similarity: ${result.similarity_score}<br>`;
                    html += '</div>';
                } else {
                    html += '<div class="error">';
                    html += '❌ Item not found in this image<br>';
                    html += `Similarity: ${result.similarity_score}<br>`;
                    html += '</div>';
                }
                html += '</div>';
                
                document.getElementById('results').innerHTML = html;
                
            } catch (error) {
                document.getElementById('results').innerHTML = 
                    `<div class="result error">❌ Search error: ${error.message}</div>`;
            }
        }

        // Load items when page loads
        loadItems();
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.post("/register-item")
async def register_item(
    name: str = Form(...),
    description: str = Form(...),
    image: UploadFile = File(...)
):
    """Register a new item"""
    item_id = str(uuid.uuid4())[:8]
    image_path = f"item_images/{item_id}_{image.filename}"
    
    # Save image
    with open(image_path, "wb") as f:
        content = await image.read()
        f.write(content)
    
    # Store item
    items_db[item_id] = {
        "id": item_id,
        "name": name,
        "description": description,
        "image_path": image_path
    }
    
    print(f"✅ Registered: {name} with ID: {item_id}")
    return {"message": "Item registered successfully!", "item_id": item_id}

@app.get("/items")
async def get_items():
    """Get all registered items"""
    return list(items_db.values())

@app.post("/search-item")
async def search_item(
    item_id: str = Form(...),
    camera_image: UploadFile = File(...)
):
    """Search for item in camera image - FIXED UUID ERROR"""
    if item_id not in items_db:
        raise HTTPException(404, "Item not found")
    
    # FIXED: Convert UUID to string before slicing
    search_id = str(uuid.uuid4())[:8]
    search_path = f"search_frames/{search_id}_{camera_image.filename}"
    
    # Save search image
    with open(search_path, "wb") as f:
        content = await camera_image.read()
        f.write(content)
    
    # Simple image comparison
    try:
        target_item = items_db[item_id]
        target_img = cv2.imread(target_item["image_path"])
        search_img = cv2.imread(search_path)
        
        if target_img is None:
            print(f"❌ Cannot read target image: {target_item['image_path']}")
            similarity = 0
        elif search_img is None:
            print(f"❌ Cannot read search image: {search_path}")
            similarity = 0
        else:
            print(f"🔍 Comparing images: {target_item['name']}")
            # Resize to same dimensions
            target_img = cv2.resize(target_img, (200, 200))
            search_img = cv2.resize(search_img, (200, 200))
            
            # Convert to HSV for better color comparison
            target_hsv = cv2.cvtColor(target_img, cv2.COLOR_BGR2HSV)
            search_hsv = cv2.cvtColor(search_img, cv2.COLOR_BGR2HSV)
            
            # Calculate histograms
            hist1 = cv2.calcHist([target_hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
            hist2 = cv2.calcHist([search_hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
            
            # Normalize
            cv2.normalize(hist1, hist1, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(hist2, hist2, 0, 1, cv2.NORM_MINMAX)
            
            # Compare
            similarity = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            similarity = max(0, similarity)  # Ensure non-negative
            
            print(f"📊 Similarity score: {similarity:.3f}")
    except Exception as e:
        print(f"❌ Comparison error: {e}")
        similarity = 0
    
    found = similarity > 0.3
    return {
        "items_found": [{"item_id": item_id, "similarity": similarity}] if found else [],
        "all_matches": [{"item_id": item_id, "similarity": similarity}],
        "similarity_score": f"{(similarity * 100):.1f}%",
        "message": "Item found!" if found else "Item not detected"
    }

@app.get("/test")
async def test():
    return {"status": "working", "items_count": len(items_db)}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "registered_items": len(items_db),
        "message": "AI Item Finder is running!"
    }

if __name__ == "__main__":
    print("🚀 AI Item Finder - FINAL FIXED VERSION")
    print("📍 Web Interface: http://localhost:8000")
    print("✅ Registration: Working")
    print("✅ Search: Fixed UUID error")
    print("⏹️  Press CTRL+C to stop")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)