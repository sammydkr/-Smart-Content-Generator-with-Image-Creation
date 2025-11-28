# content_generator.py
import os
import json
from typing import Dict, List
from openai import AzureOpenAI
from dotenv import load_dotenv
import base64
import requests

load_dotenv()

class SmartContentGenerator:
    def __init__(self):
        self.azure_openai_client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version="2023-12-01-preview",
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
        )
        
        self.dalle_endpoint = os.getenv("AZURE_OPENAI_DALLE_ENDPOINT")
        self.dalle_key = os.getenv("AZURE_OPENAI_DALLE_KEY")
        
        self.chat_deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT")
    
    def generate_blog_post(self, topic: str, tone: str = "professional", 
                          length: str = "medium") -> Dict:
        """Generate a complete blog post"""
        
        length_map = {
            "short": "300-500 words",
            "medium": "600-800 words", 
            "long": "900-1200 words"
        }
        
        prompt = f"""
        Write a {tone} blog post about: {topic}
        Length: {length_map[length]}
        
        Please structure it as follows:
        1. Engaging title
        2. Introduction paragraph
        3. 3-5 main points with subheadings
        4. Conclusion
        5. Call-to-action
        
        Make it informative and engaging.
        """
        
        response = self.azure_openai_client.chat.completions.create(
            model=self.chat_deployment,
            messages=[
                {"role": "system", "content": "You are a professional content writer and blogger."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        
        # Generate SEO suggestions
        seo_suggestions = self._generate_seo_suggestions(topic, content)
        
        return {
            "content": content,
            "seo_suggestions": seo_suggestions,
            "topic": topic,
            "tone": tone,
            "length": length
        }
    
    def generate_social_media_posts(self, topic: str, platforms: List[str]) -> Dict:
        """Generate social media content for multiple platforms"""
        
        posts = {}
        
        for platform in platforms:
            if platform == "twitter":
                prompt = f"Create 3 engaging Twitter posts about {topic}. Each should be under 280 characters and include relevant hashtags."
            elif platform == "linkedin":
                prompt = f"Create 2 professional LinkedIn posts about {topic}. Focus on business value and professional insights."
            elif platform == "instagram":
                prompt = f"Create 2 Instagram captions about {topic}. Make them engaging and include emojis. Also suggest image concepts."
            else:
                continue
            
            response = self.azure_openai_client.chat.completions.create(
                model=self.chat_deployment,
                messages=[
                    {"role": "system", "content": f"You are a social media expert specializing in {platform}."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=500
            )
            
            posts[platform] = response.choices[0].message.content
        
        return posts
    
    def generate_image(self, prompt: str, size: str = "1024x1024") -> str:
        """Generate image using DALL-E"""
        
        try:
            headers = {
                "Content-Type": "application/json",
                "api-key": self.dalle_key
            }
            
            payload = {
                "prompt": prompt,
                "size": size,
                "n": 1
            }
            
            response = requests.post(
                f"{self.dalle_endpoint}/openai/images/generations:submit",
                headers=headers,
                json=payload
            )
            
            if response.status_code == 202:
                operation_id = response.headers['Operation-Location'].split('/')[-1]
                
                # Wait for completion
                import time
                while True:
                    result_response = requests.get(
                        f"{self.dalle_endpoint}/operations/images/{operation_id}",
                        headers=headers
                    )
                    result = result_response.json()
                    
                    if result['status'] == 'succeeded':
                        return result['result']['data'][0]['url']
                    elif result['status'] == 'failed':
                        raise Exception("Image generation failed")
                    
                    time.sleep(3)
            else:
                raise Exception(f"API request failed with status {response.status_code}")
                
        except Exception as e:
            return f"Error generating image: {str(e)}"
    
    def _generate_seo_suggestions(self, topic: str, content: str) -> List[str]:
        """Generate SEO optimization suggestions"""
        
        prompt = f"""
        Analyze this blog post about {topic} and provide 5 specific SEO improvement suggestions:
        
        {content[:1000]}...
        
        Focus on:
        - Keyword optimization
        - Meta description suggestions
        - Internal linking opportunities
        - Readability improvements
        - Technical SEO considerations
        
        Provide actionable recommendations.
        """
        
        response = self.azure_openai_client.chat.completions.create(
            model=self.chat_deployment,
            messages=[
                {"role": "system", "content": "You are an SEO expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        suggestions = response.choices[0].message.content.split('\n')
        return [s.strip() for s in suggestions if s.strip() and s.strip() != '-']

# Example usage and Streamlit app
import streamlit as st

def content_generator_app():
    st.title("🚀 AI Content Generator")
    
    if 'generator' not in st.session_state:
        st.session_state.generator = SmartContentGenerator()
    
    tab1, tab2, tab3 = st.tabs(["Blog Posts", "Social Media", "Image Creation"])
    
    with tab1:
        st.header("Blog Post Generator")
        
        col1, col2 = st.columns(2)
        with col1:
            topic = st.text_input("Blog Topic", placeholder="e.g., Benefits of Renewable Energy")
            tone = st.selectbox("Tone", ["professional", "casual", "enthusiastic", "educational"])
        with col2:
            length = st.selectbox("Length", ["short", "medium", "long"])
        
        if st.button("Generate Blog Post"):
            with st.spinner("Creating your blog post..."):
                result = st.session_state.generator.generate_blog_post(topic, tone, length)
                
                st.subheader("Generated Blog Post")
                st.write(result["content"])
                
                st.subheader("SEO Suggestions")
                for suggestion in result["seo_suggestions"]:
                    st.write(f"• {suggestion}")
    
    with tab2:
        st.header("Social Media Content")
        
        topic = st.text_input("Social Media Topic", placeholder="e.g., Product Launch Announcement")
        platforms = st.multiselect(
            "Platforms",
            ["twitter", "linkedin", "instagram"],
            default=["twitter", "linkedin"]
        )
        
        if st.button("Generate Social Posts"):
            with st.spinner("Creating social media content..."):
                posts = st.session_state.generator.generate_social_media_posts(topic, platforms)
                
                for platform, content in posts.items():
                    st.subheader(f"{platform.title()} Posts")
                    st.write(content)
    
    with tab3:
        st.header("AI Image Generator")
        
        image_prompt = st.text_area("Image Prompt", 
                                  placeholder="Describe the image you want to generate...")
        size = st.selectbox("Image Size", ["1024x1024", "512x512", "256x256"])
        
        if st.button("Generate Image"):
            with st.spinner("Creating your image..."):
                image_url = st.session_state.generator.generate_image(image_prompt, size)
                
                if image_url.startswith("http"):
                    st.image(image_url, caption="Generated Image")
                    st.markdown(f"**Image URL:** {image_url}")
                else:
                    st.error(image_url)

if __name__ == "__main__":
    content_generator_app()
