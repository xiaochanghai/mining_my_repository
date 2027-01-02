from django.test import TestCase
from django.urls import reverse

from contributions.models import Commit, Developer, Project, Tag


class ContributionsListViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.project = Project.objects.create(project_name="ANT")
        first_tag = Tag.objects.create(project=cls.project, description="v1.0")
        cls.second_tag = Tag.objects.create(project=cls.project, description="v2.0")
        ana = Developer.objects.create(name="Ana")
        ben = Developer.objects.create(name="Ben")
        cls.first = Commit.objects.create(tag=first_tag, hash="abc123", author=ben, committer=ben)
        cls.second = Commit.objects.create(tag=cls.second_tag, hash="def456", author=ben, committer=ben)
        cls.third = Commit.objects.create(tag=cls.second_tag, hash="fed654", author=ana, committer=ana)

    def test_should_list_all_commits_ordered_by_tag_and_author(self):
        response = self.client.get(reverse("index"))

        self.assertTemplateUsed(response, "contributions/index.html")
        self.assertIsNone(response.context["current_tag_filter"])
        self.assertEqual(list(response.context["latest_commit_list"]), [self.first, self.third, self.second])

    def test_should_list_only_commits_from_the_selected_tag(self):
        response = self.client.post(reverse("index"), {"tag_filter_id": self.second_tag.pk})

        self.assertEqual(response.context["current_tag_filter"], self.second_tag)
        self.assertEqual(list(response.context["latest_commit_list"]), [self.third, self.second])
        self.assertNotContains(response, self.first.hash)

    def test_should_show_an_empty_page_for_a_tag_without_commits(self):
        empty_tag = Tag.objects.create(project=self.project, description="v3.0")

        response = self.client.post(reverse("index"), {"tag_filter_id": empty_tag.pk})

        self.assertEqual(response.context["current_tag_filter"], empty_tag)
        self.assertEqual(response.context["latest_commit_list"].paginator.count, 0)
        self.assertContains(response, "No commits are available")


class CommitDetailViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        project = Project.objects.create(project_name="ANT")
        tag = Tag.objects.create(project=project, description="v1.0")
        author = Developer.objects.create(name="Ana")
        Commit.objects.create(tag=tag, hash="abc123", author=author, committer=author)
        cls.commit = Commit.objects.create(tag=tag, hash="def456", author=author, committer=author)

    def test_should_show_the_commit_selected_by_primary_key(self):
        response = self.client.get(reverse("detail", args=[self.commit.pk]))

        self.assertTemplateUsed(response, "contributions/detail.html")
        self.assertEqual(response.context["commit"], self.commit)
        self.assertContains(response, self.commit.hash)

    def test_should_show_the_search_form_without_a_commit(self):
        response = self.client.get(reverse("detail_by_hash"))

        self.assertContains(response, 'name="hash"')
        self.assertNotContains(response, self.commit.hash)

    def test_should_show_the_commit_matching_the_submitted_hash(self):
        response = self.client.post(reverse("detail_by_hash"), {"hash": self.commit.hash})

        self.assertEqual(response.context["commit"], self.commit)
        self.assertEqual(response.context["current_commit_hash"], self.commit.hash)
        self.assertContains(response, "Commit details")

    def test_should_keep_an_unknown_hash_in_the_search_form_without_showing_a_commit(self):
        response = self.client.post(reverse("detail_by_hash"), {"hash": "bad123"})

        self.assertIsNone(response.context["commit"])
        self.assertContains(response, 'value="bad123"')
        self.assertNotContains(response, "Commit details")
