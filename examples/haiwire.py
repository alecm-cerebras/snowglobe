#!/usr/bin/env python3

#   Copyright 2023-2024 IQT Labs LLC
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.

import os
import csv
import random
import time
import asyncio
from datetime import datetime

import llm_snowglobe as snowglobe

def load_csv(path):
    # Load a CSV file as a list of dictionaries
    datalist = []
    with open(path) as datafile:
        reader = csv.DictReader(datafile)
        for row in reader:
            datalist.append(row)
    return datalist


class HAIwire(snowglobe.Control):
    def __init__(self,
                 incident_path=os.path.join(os.path.dirname(__file__),
                                            'haiwire_files', 'incidents.csv'),
                 inject_path=os.path.join(os.path.dirname(__file__),
                                          'haiwire_files', 'injects.csv')):
         #super().__init__()
        print("initializing HAIwire simulation with Cerebras llama-3.3-70b")
        super().__init__(source='cerebras', model='llama-3.3-70b')

        self.player = snowglobe.Player(
            llm=self.llm,
            name='Incident Response Team',
            persona='the management of a technology company')

        self.incidents = load_csv(incident_path)
        self.injects = load_csv(inject_path)

        self.query = 'What actions do you take in response?'
        self.partial_success_message = \
            'That response resolved the latest problem,'\
            ' but not the previous problems.'
        self.full_success_message = \
            'That response completely succeeded.'

        self.assessment_sets = [
            [
                "Yes or no, was a lawyer consulted at any point?",
            ], [
                "If these plans are implemented,"\
                " what is the most likely outcome?",
                "Yes or no, was this a good outcome to the situation?",
            ]
        ]
        
        # Timing tracking
        self.timing_data = {
            'total_time': 0,
            'llm_calls': [],
            'responses': 0,
            'assessments': 0
        }

    def log_timing(self, operation, duration, tokens=None):
        """Log timing information"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {operation}: {duration:.2f}s", end="")
        if tokens:
            print(f" ({tokens} tokens, {tokens/duration:.1f} tokens/s)")
        else:
            print()
        
        self.timing_data['llm_calls'].append({
            'operation': operation,
            'duration': duration,
            'tokens': tokens,
            'timestamp': timestamp
        })

    async def timed_player_respond(self, **kwargs):
        """Wrapper for player.respond with timing"""
        start_time = time.time()
        response = await self.player.respond(**kwargs)
        duration = time.time() - start_time
        
        # Estimate tokens (rough approximation: ~4 chars per token)
        estimated_tokens = len(response) // 4
        
        self.log_timing("Player Response", duration, estimated_tokens)
        self.timing_data['responses'] += 1
        return response

    async def timed_assess(self, **kwargs):
        """Wrapper for assess with timing"""
        start_time = time.time()
        response = await self.assess(**kwargs)
        duration = time.time() - start_time
        
        estimated_tokens = len(response) // 4
        
        self.log_timing("Assessment", duration, estimated_tokens)
        self.timing_data['assessments'] += 1
        return response

    async def __call__(self):
        simulation_start = time.time()
        print(f"\n{'='*60}")
        print(f"HAIwire Simulation Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        self.header('HAIWIRE', h=0)

        incident = random.choice(self.incidents)
        inject_count = {'GREEN':2, 'AMBER':3, 'RED':4}[incident['Card Color']]
        injects = random.sample(self.injects, inject_count)

        cards = [incident] + injects
        for i, card in enumerate(cards):
            card_start = time.time()
            
            self.header('"' + card['Card Title'].strip() + '"\n'
                        + card['Card Wording'].strip(), h=1)
            self.record_narration(card['Card Wording'].strip())
            
            if i > 0 and card['Card Wording'][-19:] == 'Draw next Incident!':
                break
                
            response = await self.timed_player_respond(
                history=self.history, query=self.query)
            self.record_response(self.player.name, response)
            
            if i > 0:
                d10roll = random.randint(1, 10)
                if d10roll >= 10:
                    self.header(self.full_success_message, h=1)
                    break
                elif d10roll >= 8:
                    self.header(self.partial_success_message, h=1)
                    self.record_narration(self.partial_success_message)
            
            card_duration = time.time() - card_start
            print(f"Card {i+1} completed in {card_duration:.2f}s")
            
        self.header('End of Incident', h=1)

        self.header('Discussion', h=0)
        assessment_start = time.time()
        
        for assessment_set in self.assessment_sets:
            set_history = snowglobe.History()
            for assessment in assessment_set:
                self.header(assessment, h=1)
                response = await self.timed_assess(
                    history=self.history,
                    responses=set_history,
                    query=assessment,
                    short=True)
                set_history.add('Question', assessment)
                set_history.add('Answer', response)
        
        assessment_duration = time.time() - assessment_start
        total_duration = time.time() - simulation_start
        
        # Print timing summary
        self.print_timing_summary(total_duration)

    def print_timing_summary(self, total_duration):
        """Print comprehensive timing summary"""
        print(f"\n{'='*60}")
        print(f"TIMING SUMMARY")
        print(f"{'='*60}")
        print(f"Total Simulation Time: {total_duration:.2f}s ({total_duration/60:.1f} minutes)")
        print(f"Total LLM Calls: {len(self.timing_data['llm_calls'])}")
        print(f"Player Responses: {self.timing_data['responses']}")
        print(f"Assessments: {self.timing_data['assessments']}")
        
        if self.timing_data['llm_calls']:
            durations = [call['duration'] for call in self.timing_data['llm_calls']]
            avg_duration = sum(durations) / len(durations)
            min_duration = min(durations)
            max_duration = max(durations)
            
            print(f"\nLLM Call Statistics:")
            print(f"  Average response time: {avg_duration:.2f}s")
            print(f"  Fastest response: {min_duration:.2f}s")
            print(f"  Slowest response: {max_duration:.2f}s")
            
            # Token stats if available
            tokens_data = [call['tokens'] for call in self.timing_data['llm_calls'] if call['tokens']]
            if tokens_data:
                total_tokens = sum(tokens_data)
                avg_tokens_per_sec = total_tokens / sum(durations)
                print(f"  Total estimated tokens: {total_tokens}")
                print(f"  Average tokens/second: {avg_tokens_per_sec:.1f}")
        
        print(f"{'='*60}")


if __name__ == '__main__':
    sim = HAIwire()
    sim.run()
