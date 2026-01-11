# AI Teacher Availability Extractor

An AI-powered web application that extracts teacher availability from timetable PDFs using Google's Gemini AI.

## Features

- 📄 Upload PDF timetables
- 🤖 AI-powered extraction using Gemini 2.0 Flash
- 📊 Visual display of teacher availability
- 💾 Export results to CSV format
- 🐳 Docker-based deployment
- 🎨 Modern, responsive UI

## Requirements

- Docker
- Docker Compose

## Quick Start

1. Clone the repository
2. Run the application:

```bash
docker compose up --build
```

3. Open your browser and navigate to:
```
http://localhost:8010
```

## Usage

1. **Upload PDF**: Click the upload area or drag and drop your timetable PDF
2. **Process**: Click "Process PDF" to extract availability using AI
3. **View Results**: See teacher availability displayed in a table format
4. **Download CSV**: Click "Download as CSV" to export the results

## Project Structure

```
AI_AVAILABILITY_EXTRACTOR/
├── app.py                 # Flask backend application
├── templates/
│   └── index.html        # Frontend interface
├── Dockerfile            # Docker configuration
├── docker-compose.yml    # Docker Compose setup
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables
└── README.md            # This file
```

## Configuration

The application uses port 8010 by default. To change this, modify the port mapping in `docker-compose.yml`.

The Gemini API key is pre-configured in the `.env` file. You can update it if needed.

## Technologies Used

- **Backend**: Python Flask
- **AI**: Google Gemini 2.0 Flash
- **PDF Processing**: PyPDF2
- **Frontend**: HTML, CSS, JavaScript
- **Deployment**: Docker & Docker Compose

## How It Works

1. User uploads a PDF timetable
2. PyPDF2 extracts text from the PDF
3. Text is sent to Gemini AI with a specialized prompt
4. AI analyzes and returns structured availability data
5. Results are displayed in a table and can be exported to CSV

## License

MIT License

## Author

Built with ❤️ using AI
