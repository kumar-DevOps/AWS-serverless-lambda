import boto3
import json

def lambda_handler(event, context):
    comprehend = boto3.client('comprehend')

    # Handle both direct test events and API Gateway payloads
    review_text = ""

    # Case 1: Direct test event {"review": "..."}
    if "review" in event:
        review_text = event["review"]

    # Case 2: API Gateway event {"body": "{\"review\": \"...\"}"}
    elif "body" in event:
        try:
            body = json.loads(event["body"])
            review_text = body.get("review", "")
        except Exception as e:
            print(f"Error parsing body: {e}")

    if not review_text:
        print("No review text found in event.")
        return {
            'statusCode': 400,
            'body': json.dumps('No review provided')
        }

    # Call Amazon Comprehend for sentiment analysis
    response = comprehend.detect_sentiment(
        Text=review_text,
        LanguageCode='en'
    )

    sentiment = response['Sentiment']
    sentiment_scores = response['SentimentScore']

    # Log results
    print(f"Review: {review_text}")
    print(f"Detected Sentiment: {sentiment}")
    print(f"Sentiment Scores: {json.dumps(sentiment_scores, indent=2)}")

    return {
        'statusCode': 200,
        'body': json.dumps({
            'review': review_text,
            'sentiment': sentiment,
            'scores': sentiment_scores
        })
    }
