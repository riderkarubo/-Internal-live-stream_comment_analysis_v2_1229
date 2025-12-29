"""文字起こしテキストパーサーモジュール"""
import re
import sys
from typing import List, Dict


def parse_transcript(file_path: str) -> List[Dict]:
    """
    文字起こしテキストファイルをパースして回答箇所を抽出（行単位で処理）
    
    Args:
        file_path: 文字起こしテキストファイルのパス
        
    Returns:
        回答箇所のリスト（各要素はタイムコード、話者名、発言内容を含む辞書）
    """
    answers = []
    
    # タイムコードのパターン（例: 00:00:00:01 - 00:00:11:22）
    time_pattern = re.compile(r'(\d{2}:\d{2}:\d{2}:\d{2})\s*-\s*(\d{2}:\d{2}:\d{2}:\d{2})')
    
    # 話者名のパターン（例: 話者 1）
    speaker_pattern = re.compile(r'話者\s*\d+')
    
    current_timecode = None
    current_speaker = None
    current_text_lines = []
    skipped_count = 0
    invalid_count = 0
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        print(f"DEBUG [文字起こしパース] ファイルを読み込みました: {total_lines}行", file=sys.stderr)
        
        # 行単位で処理
        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            
            # 空行の場合は次の行へ
            if not line:
                # 空行で区切られたセクションの終了を検出
                if current_timecode and current_speaker and current_text_lines:
                    # データ検証: タイムコード、話者、テキストがすべて存在するか確認
                    text_content = '\n'.join(current_text_lines).strip()
                    if _validate_answer_data(current_timecode, current_speaker, text_content):
                        answers.append({
                            'start_time': current_timecode[0],
                            'end_time': current_timecode[1],
                            'speaker': current_speaker,
                            'text': text_content
                        })
                    else:
                        skipped_count += 1
                        print(f"警告: 行{line_num}付近のデータが無効のためスキップしました（タイムコード: {current_timecode[0] if current_timecode else 'なし'}, 話者: {current_speaker or 'なし'}, テキスト: {'あり' if text_content else 'なし'}）", file=sys.stderr)
                    
                    # 状態をリセット
                    current_timecode = None
                    current_speaker = None
                    current_text_lines = []
                continue
            
            # タイムコード行を検出
            time_match = time_pattern.match(line)
            if time_match:
                # 前の回答を保存（空行で区切られていない場合）
                if current_timecode and current_speaker and current_text_lines:
                    text_content = '\n'.join(current_text_lines).strip()
                    if _validate_answer_data(current_timecode, current_speaker, text_content):
                        answers.append({
                            'start_time': current_timecode[0],
                            'end_time': current_timecode[1],
                            'speaker': current_speaker,
                            'text': text_content
                        })
                    else:
                        skipped_count += 1
                        print(f"警告: 行{line_num}付近のデータが無効のためスキップしました（タイムコード: {current_timecode[0] if current_timecode else 'なし'}, 話者: {current_speaker or 'なし'}, テキスト: {'あり' if text_content else 'なし'}）", file=sys.stderr)
                
                # 新しいタイムコードを設定
                current_timecode = (time_match.group(1), time_match.group(2))
                current_speaker = None
                current_text_lines = []
                continue
            
            # 話者行を検出（タイムコードが設定されている場合のみ）
            if current_timecode and not current_speaker:
                speaker_match = speaker_pattern.match(line)
                if speaker_match:
                    current_speaker = speaker_match.group(0)
                    continue
            
            # テキスト行（タイムコードと話者が設定されている場合）
            if current_timecode and current_speaker:
                current_text_lines.append(line)
                continue
            
            # 予期しない行の場合はスキップ
            invalid_count += 1
            if invalid_count <= 10:  # 最初の10件のみ警告を表示
                print(f"警告: 行{line_num}は予期しない形式です: {line[:50]}...", file=sys.stderr)
        
        # 最後の回答を保存（ファイル終端の場合）
        if current_timecode and current_speaker and current_text_lines:
            text_content = '\n'.join(current_text_lines).strip()
            if _validate_answer_data(current_timecode, current_speaker, text_content):
                answers.append({
                    'start_time': current_timecode[0],
                    'end_time': current_timecode[1],
                    'speaker': current_speaker,
                    'text': text_content
                })
            else:
                skipped_count += 1
                print(f"警告: ファイル終端のデータが無効のためスキップしました（タイムコード: {current_timecode[0] if current_timecode else 'なし'}, 話者: {current_speaker or 'なし'}, テキスト: {'あり' if text_content else 'なし'}）", file=sys.stderr)
        
        # デバッグ情報を出力
        print(f"DEBUG [文字起こしパース] パース完了: {len(answers)}件の回答を抽出しました", file=sys.stderr)
        print(f"DEBUG [文字起こしパース] スキップされたデータ: {skipped_count}件", file=sys.stderr)
        print(f"DEBUG [文字起こしパース] 予期しない行: {invalid_count}件", file=sys.stderr)
        
        # 話者ごとの統計
        speaker_counts = {}
        for answer in answers:
            speaker = answer['speaker']
            speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
        
        print(f"DEBUG [文字起こしパース] 話者ごとの件数:", file=sys.stderr)
        for speaker, count in sorted(speaker_counts.items()):
            print(f"  {speaker}: {count}件", file=sys.stderr)
        
        # サンプルデータを出力
        if len(answers) > 0:
            print(f"DEBUG [文字起こしパース] 最初の3件のサンプル:", file=sys.stderr)
            for i, answer in enumerate(answers[:3], start=1):
                print(f"  [{i}] 話者: {answer['speaker']}, 開始時間: {answer['start_time']}, 終了時間: {answer['end_time']}, テキスト長: {len(answer['text'])}文字", file=sys.stderr)
                print(f"      テキスト: {answer['text'][:100]}...", file=sys.stderr)
        
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません: {file_path}", file=sys.stderr)
        raise
    except Exception as e:
        print(f"エラー: ファイルのパース中にエラーが発生しました: {str(e)}", file=sys.stderr)
        raise
    
    return answers


def _validate_answer_data(timecode: tuple, speaker: str, text: str) -> bool:
    """
    回答データの検証（タイムコード、話者、テキストの存在確認）
    
    Args:
        timecode: タイムコードのタプル（開始時間、終了時間）
        speaker: 話者名
        text: テキスト内容
        
    Returns:
        検証が成功した場合True
    """
    # タイムコードの検証
    if not timecode or len(timecode) != 2:
        return False
    if not timecode[0] or not timecode[1]:
        return False
    
    # 話者の検証
    if not speaker or not speaker.strip():
        return False
    
    # テキストの検証
    if not text or not text.strip():
        return False
    
    return True


def timecode_to_seconds(timecode: str) -> int:
    """
    タイムコード（HH:MM:SS:FF形式）を秒に変換
    
    Args:
        timecode: タイムコード文字列（例: "00:00:05:30"）
        
    Returns:
        秒数
    """
    parts = timecode.split(':')
    if len(parts) == 4:
        hours, minutes, seconds, frames = map(int, parts)
        # フレームを秒に変換（30fpsを仮定）
        total_seconds = hours * 3600 + minutes * 60 + seconds + frames / 30.0
        return int(total_seconds)
    elif len(parts) == 3:
        hours, minutes, seconds = map(int, parts)
        return hours * 3600 + minutes * 60 + seconds
    return 0


def parse_qa_transcript(file_path: str) -> List[Dict]:
    """
    Q&A形式の文字起こしテキストファイルをパースして質問と回答を抽出
    
    形式例:
    Q1: {19:08:24} 質問内容（質問者名）
    A1: 回答内容
    
    Args:
        file_path: 文字起こしテキストファイルのパス
        
    Returns:
        質問と回答のペアのリスト（各要素はタイムコード、質問内容、質問者名、回答内容を含む辞書）
    """
    qa_pairs = []
    
    # 質問行のパターン（例: Q1: {19:08:24} 質問内容（質問者名））
    question_pattern = re.compile(r'Q(\d+):\s*\{(\d{2}:\d{2}:\d{2})\}\s*(.+?)(?:\s*（(.+?)）)?$')
    
    # 回答行のパターン（例: A1: 回答内容）
    answer_pattern = re.compile(r'A(\d+):\s*(.+)$')
    
    current_question = None
    current_answer = None
    skipped_count = 0
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        print(f"DEBUG [Q&Aパース] ファイルを読み込みました: {total_lines}行", file=sys.stderr)
        
        # 行単位で処理
        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            
            # 空行の場合は次の行へ
            if not line:
                # 空行で区切られたセクションの終了を検出
                if current_question and current_answer:
                    # データ検証: タイムコード、質問、回答がすべて存在するか確認
                    if _validate_qa_data(current_question, current_answer):
                        qa_pairs.append({
                            'question_number': current_question['number'],
                            'timecode': current_question['timecode'],
                            'question_text': current_question['text'],
                            'questioner': current_question.get('questioner', ''),
                            'answer_text': current_answer['text']
                        })
                    else:
                        skipped_count += 1
                        print(f"警告: 行{line_num}付近のQ&Aデータが無効のためスキップしました", file=sys.stderr)
                    
                    # 状態をリセット
                    current_question = None
                    current_answer = None
                continue
            
            # 質問行を検出
            question_match = question_pattern.match(line)
            if question_match:
                # 前のQ&Aペアを保存（空行で区切られていない場合）
                if current_question and current_answer:
                    if _validate_qa_data(current_question, current_answer):
                        qa_pairs.append({
                            'question_number': current_question['number'],
                            'timecode': current_question['timecode'],
                            'question_text': current_question['text'],
                            'questioner': current_question.get('questioner', ''),
                            'answer_text': current_answer['text']
                        })
                    else:
                        skipped_count += 1
                        print(f"警告: 行{line_num}付近のQ&Aデータが無効のためスキップしました", file=sys.stderr)
                
                # 新しい質問を設定
                question_number = question_match.group(1)
                timecode = question_match.group(2)
                question_text = question_match.group(3).strip()
                questioner = question_match.group(4) if question_match.group(4) else ''
                
                current_question = {
                    'number': question_number,
                    'timecode': timecode,
                    'text': question_text,
                    'questioner': questioner
                }
                current_answer = None
                continue
            
            # 回答行を検出
            answer_match = answer_pattern.match(line)
            if answer_match:
                answer_number = answer_match.group(1)
                answer_text = answer_match.group(2).strip()
                
                # 質問番号と回答番号が一致するか確認
                if current_question and current_question['number'] == answer_number:
                    current_answer = {
                        'number': answer_number,
                        'text': answer_text
                    }
                else:
                    # 番号が一致しない場合は警告
                    print(f"警告: 行{line_num}で回答番号が一致しません（質問: {current_question['number'] if current_question else 'なし'}, 回答: {answer_number}）", file=sys.stderr)
                continue
        
        # 最後のQ&Aペアを保存（ファイル終端の場合）
        if current_question and current_answer:
            if _validate_qa_data(current_question, current_answer):
                qa_pairs.append({
                    'question_number': current_question['number'],
                    'timecode': current_question['timecode'],
                    'question_text': current_question['text'],
                    'questioner': current_question.get('questioner', ''),
                    'answer_text': current_answer['text']
                })
            else:
                skipped_count += 1
                print(f"警告: ファイル終端のQ&Aデータが無効のためスキップしました", file=sys.stderr)
        
        # デバッグ情報を出力
        print(f"DEBUG [Q&Aパース] パース完了: {len(qa_pairs)}件のQ&Aペアを抽出しました", file=sys.stderr)
        print(f"DEBUG [Q&Aパース] スキップされたデータ: {skipped_count}件", file=sys.stderr)
        
        # サンプルデータを出力
        if len(qa_pairs) > 0:
            print(f"DEBUG [Q&Aパース] 最初の3件のサンプル:", file=sys.stderr)
            for i, qa in enumerate(qa_pairs[:3], start=1):
                print(f"  [{i}] Q{qa['question_number']}: {qa['timecode']} - {qa['question_text'][:50]}...", file=sys.stderr)
                print(f"      A{qa['question_number']}: {qa['answer_text'][:50]}...", file=sys.stderr)
        
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません: {file_path}", file=sys.stderr)
        raise
    except Exception as e:
        print(f"エラー: ファイルのパース中にエラーが発生しました: {str(e)}", file=sys.stderr)
        raise
    
    return qa_pairs


def extract_questions_from_transcript(file_path: str) -> List[Dict]:
    """
    文字起こしテキストファイルから質問のみを抽出
    
    Args:
        file_path: 文字起こしテキストファイルのパス
        
    Returns:
        質問のリスト（各要素はタイムコード、質問内容、質問者名を含む辞書）
    """
    qa_pairs = parse_qa_transcript(file_path)
    
    # 質問のみを抽出
    questions = []
    for qa in qa_pairs:
        questions.append({
            'question_number': qa['question_number'],
            'timecode': qa['timecode'],
            'question_text': qa['question_text'],
            'questioner': qa.get('questioner', '')
        })
    
    print(f"DEBUG [質問抽出] {len(questions)}件の質問を抽出しました", file=sys.stderr)
    
    return questions


def _validate_qa_data(question: Dict, answer: Dict) -> bool:
    """
    Q&Aデータの検証（タイムコード、質問、回答の存在確認）
    
    Args:
        question: 質問データの辞書
        answer: 回答データの辞書
        
    Returns:
        検証が成功した場合True
    """
    # タイムコードの検証
    if not question or 'timecode' not in question:
        return False
    if not question['timecode'] or not question['timecode'].strip():
        return False
    
    # 質問テキストの検証
    if 'text' not in question or not question['text'] or not question['text'].strip():
        return False
    
    # 回答テキストの検証
    if not answer or 'text' not in answer:
        return False
    if not answer['text'] or not answer['text'].strip():
        return False
    
    return True

