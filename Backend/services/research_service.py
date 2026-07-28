import requests

class ResearchService:

    def search_papers(self, idea):

        try:

            url = f"https://api.semanticscholar.org/graph/v1/paper/search?query={idea}&limit=3"

            response = requests.get(url, timeout=10)

            if response.status_code != 200:
                return []

            data = response.json()
            papers = []
            for paper in data.get("data", []):
                title = paper.get("title")
                if title:
                    papers.append({"title": title, "year": paper.get("year")})
            return papers

        except Exception:
            return []