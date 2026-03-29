# CipherLogic

CipherLogic is a secure, Flask-based web application designed for personal file storage and management. It provides users with a dedicated server-side storage space where they can upload, browse, download, and delete files securely. The application features user authentication and action logging to ensure a personalized and trackable experience.

## Key Features

-   **Secure User Authentication**: Robust login and registration system.
-   **Server-Side File Management**: Upload, browse, download, and delete files from your personal vault.
-   **Interactive 3D UI**: High-end particle backgrounds and modern glassmorphism design.
-   **Insights Dashboard**: Visualize your storage usage and file distributions.
-   **Action Logging**: Keep track of all major actions performed in your vault.

## Project Structure

```
CipherLogic/
├── app.py              # Main Flask application
├── static/             # Static assets (JS, CSS, Images)
│   ├── crypto.js       # Client-side encryption logic
│   ├── global-background.js # 3D Particle system
│   └── global-styles.css    # Global theme and glassmorphism
├── templates/          # HTML templates
│   ├── login.html      # Landing and Auth page
│   ├── dashboard.html  # Main vault interface
│   └── insights.html   # Statistics and analytics
└── instance/           # Database and local configurations
```

## Getting Started

Follow these steps to set up and run the CipherLogic project locally.

### Prerequisites

-   Python 3.x
-   pip (Python package installer)

### Installation

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/kishoreselvam1909-code/cipherlogic.git
    cd cipherlogic
    ```

2.  **Set up Virtual Environment**:
    ```bash
    python -m venv .venv
    source .venv/bin/Scripts/activate  # On Windows: .venv\Scripts\activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment**:
    Create a `.env` file in the root directory and add your credentials:
    ```env
    GMAIL_EMAIL=your_email@gmail.com
    GMAIL_APP_PASSWORD=your_app_password
    ```

### Running the Application

1.  **Start the Flask Server**:
    ```bash
    python app.py
    ```

2.  **Access the App**:
    Open your browser and navigate to `http://localhost:5001`.

## Security Note

CipherLogic uses client-side encryption for file handling. Ensure you keep your encryption keys safe, as they are not stored on the server.

---
Developed by Kishore Selvam
