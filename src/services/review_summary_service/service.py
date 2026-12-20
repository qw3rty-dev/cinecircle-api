import os
from datetime import UTC, datetime

from dotenv import load_dotenv
from groq import AsyncGroq

from src.services.redis_service.cache_media import get_cache, set_cache
from src.services.tmdb.service import get_tmdb_reviews

from .schema import GroqReviewResponse

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = AsyncGroq(api_key=GROQ_API_KEY)



def extract_reviews(data):
    reviews=[]
    if data.get("total_results") == 0:
        return reviews
    results = data.get("results")
    for review in results:
        item = {
            "rating": review.get("author_details", {}).get("rating"),
            "content": review.get("content")
        }
        reviews.append(item)
    return reviews


async def groq_summary_generator(reviews):
    prompt = f"""
                Summarize the following media reviews.
                Reviews: {reviews}
                """

    response = await client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
        {
            "role": "system",
            "content": "Summarize supplied movie reviews. Avoid spoilers and invented facts"
        },
        {"role":"user",
        "content":prompt}
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "review_summary",
                "strict": True,
                "schema": GroqReviewResponse.model_json_schema()
            }
        }
    )
    summary = GroqReviewResponse.model_validate_json(response.choices[0].message.content)

    return summary.model_dump()



async def get_tmdb_reviews_summary(tmdb_id,media_type,client,redis_client):
    # start = time.perf_counter()
    key = f"reviews:summary:{tmdb_id}:{media_type.value}"
    cached_result = await get_cache(key,redis_client)
    if cached_result is not None:
        # print(f"took {time.perf_counter() - start:.2f}s")
        return cached_result
    
    tmdb_review_data = await get_tmdb_reviews(client,redis_client,tmdb_id,media_type)
    reviews= extract_reviews(tmdb_review_data)
    meta = {
        "reviews_analyzed": len(reviews),
        "total_reviews": tmdb_review_data.get("total_results"),
        "generated_at": str(datetime.now(UTC))
    }
    summary_response = {
        "meta":meta
    }
    if reviews == []:
        empty_summary = {
            "overview": "No reviews available yet to generate a summary.",
            "positives":[],
            "negatives":[]
        }
        summary_response["summary"] = empty_summary
        await set_cache(key,3600,summary_response,redis_client)
    else:
        groq_response = await groq_summary_generator(reviews)
        summary_response["summary"] = groq_response
        await set_cache(key,604800,summary_response,redis_client)
    # print(f"took {time.perf_counter() - start:.2f}s")
    return summary_response
