# Google Gemini AI Setup Guide

ExamBot now uses Google Gemini AI instead of OpenAI for question generation. Follow these steps to set up Gemini AI:

## 1. Get Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated API key

## 2. Configure Environment

1. Open your `.env` file in the project root
2. Replace the OpenAI key with your Gemini key:
   ```
   GEMINI_API_KEY=your-gemini-api-key-here
   ```

## 3. Install Dependencies

The Google Generative AI package has been installed. If you need to reinstall:

```bash
pip install google-generativeai
```

## 4. Test the Integration

Run the test command to verify everything works:

```bash
python manage.py test_gemini
```

## 5. Features

### Advantages of Gemini over OpenAI:
- **Free tier available**: Generous free usage limits
- **Better multilingual support**: Excellent support for various languages
- **Faster response times**: Generally quicker API responses
- **Google integration**: Seamless integration with Google services
- **Advanced reasoning**: Strong performance on educational content

### Supported Question Types:
- Multiple Choice Questions (MCQ)
- Short Answer Questions
- Long Answer Questions
- True/False Questions

### Difficulty Levels:
- Easy
- Medium
- Hard

## 6. Usage

The AI question generation works the same way as before:

1. Go to "AI Question Papers" in the dashboard
2. Select subject and configure your requirements
3. Click "Generate with AI"
4. Review and edit the generated questions
5. Save or export your question paper

## 7. Troubleshooting

### Common Issues:

**Error: "Gemini API key not configured"**
- Make sure you've added `GEMINI_API_KEY` to your `.env` file
- Restart the Django server after adding the key

**Error: "google-generativeai package not installed"**
- Run: `pip install google-generativeai`

**Error: "API key invalid"**
- Verify your API key is correct
- Check if you have API access enabled in Google AI Studio

**Error: "Rate limit exceeded"**
- You've exceeded the free tier limits
- Wait for the quota to reset or upgrade your plan

## 8. API Limits

### Free Tier:
- 15 requests per minute
- 1,500 requests per day
- 1 million tokens per minute

### Paid Tier:
- Higher rate limits available
- Pay-per-use pricing
- Enterprise support

For more information, visit the [Gemini API documentation](https://ai.google.dev/docs).