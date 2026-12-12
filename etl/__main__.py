"""Command-line interface for migration, execution and evidence capture."""

import argparse
import json
import logging
from uuid import uuid4

from .benchmark import benchmark
from .extraction import atomic_json
from .fixtures import generate
from .loading import migrate, snapshot
from .pipeline import STAGES, execute_stage, run_batch


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m etl', description='TripPulse monthly NYC Taxi warehouse pipeline')
    subcommands = parser.add_subparsers(dest='command', required=True)
    subcommands.add_parser('migrate', help='apply checked database migrations')

    run = subcommands.add_parser('run', help='execute all pipeline stages for one monthly batch')
    stage = subcommands.add_parser('stage', help='execute an individual stage for an existing run key')
    stage.add_argument('stage', choices=STAGES)
    for command in (run, stage):
        command.add_argument('--month', required=True)
        command.add_argument('--run-key', required=command is stage)
        command.add_argument('--sample-size', type=int, default=200000)
        command.add_argument('--work-dir')
        command.add_argument('--fixture-dir')

    status = subcommands.add_parser('snapshot', help='compute fact and analytical checksums')
    status.add_argument('--output')
    timing = subcommands.add_parser('benchmark', help='capture execution plans and measurements')
    timing.add_argument('--samples', type=int, default=5)
    timing.add_argument('--output')
    fixtures = subcommands.add_parser('fixtures', help='generate the synthetic CI fixtures')
    fixtures.add_argument('--output', required=True)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    if args.command == 'migrate':
        migrate()
        return 0
    if args.command == 'fixtures':
        print(generate(args.output))
        return 0
    if args.command in ('run', 'stage'):
        options = {'work_dir': args.work_dir, 'fixture_dir': args.fixture_dir}
        if args.command == 'run':
            result = run_batch(args.month, args.run_key or f'cli-{uuid4()}', args.sample_size, **options)
        else:
            result = execute_stage(args.stage, args.month, args.run_key, args.sample_size, **options)
    else:
        result = snapshot() if args.command == 'snapshot' else benchmark(samples=args.samples)
        if args.output:
            atomic_json(args.output, result)
    print(json.dumps(result, default=str, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
