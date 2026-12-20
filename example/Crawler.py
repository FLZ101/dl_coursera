import argparse
import logging

import requests

from dl_coursera.lib.TaskScheduler import TaskScheduler
from dl_coursera.Crawler import Crawler

COURSES = [
    '20cnwm',
    'advanced-modeling',
    'algorithms-part1',
    'complex-analysis',
    'crypto',
    'game-theory-1',
    'genetic-lab',
    'happiness',
    'learning-how-to-learn',
    'lisan-youhua-jianmo-jichupian',
    'ma-ke-si',
    'machine-design1',
    'machine-learning',
    'mathematical-thinking',
    'modern-postmodern-1',
    'networks-illustrated',
    'renqun-wangluo',
    'shengwu-yanhua',
    'understanding-arguments',
    'yoga',
]


def test_crawler(courses=None, is_spec=False):
    courses = list(courses) if courses else list(COURSES)
    with TaskScheduler() as ts, requests.Session() as sess:
        ts.start(n_worker=1)
        crawler = Crawler(ts=ts, sess=sess)
        crawler.login()

        for _ in courses:
            crawler.crawl(slug=_, is_spec=is_spec)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Crawl Coursera courses to test the crawler'
    )
    parser.add_argument(
        '--spec',
        action='store_true',
        help='treat the given slugs as specializations',
    )
    parser.add_argument(
        'slugs',
        nargs='*',
        help='course or specialization slugs to test (default: all built-in courses)',
    )
    args = parser.parse_args(argv)
    courses = args.slugs or COURSES
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        style='%',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    logging.info(
        'Testing %d %s(s): %s',
        len(courses),
        'specialization' if args.spec else 'course',
        ', '.join(courses),
    )
    test_crawler(courses, is_spec=args.spec)


if __name__ == '__main__':
    main()
