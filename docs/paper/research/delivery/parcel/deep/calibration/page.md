## Page composition

Each function in `services.py` takes one positional list of zero to ten words.
Each word has one to eight lowercase ASCII letters. Joined text concatenates
the words without separators. Indices, ranks and offsets start at zero.
Process words in input order and report indices in increasing order unless
specified otherwise. A subsequence preserves order and may skip elements.
Use tuples for all sequences including empty and nested ones, except strings.
Interpret each report independently. Preserve duplicates unless specified.

1. `page_wrap` Set lines of up to 10 characters including a space between adjacent words. Minimize summed squared unused width on all lines including the last. Return (cost, exclusive line ends), preferring lexicographically earliest ends.

2. `page_chain` Choose a longest subsequence with each last letter matching the next first letter. Prefer greatest total letters then lexicographically earliest indices. Return (indices, words).

3. `page_repeat` Find the longest nonoverlapping repeat of a substring in the joined text. Break ties by lexicographically least substring then earliest pair of starts. Return (substring, first start, second start), or ("",-1,-1).

4. `page_mirror` Partition the joined text into the fewest palindromic substrings. Return (piece count, pieces), preferring lexicographically least pieces.

5. `page_proof` For each word after the first choose the nearest earlier word by unit insertion, deletion and substitution distance, latest index on ties. Return (sequence of (earlier index, distance), sum of distances).

6. `page_rotors` Group words that are cyclic rotations. Return one (least rotation, member indices, left rotation amounts) per group in first appearance order. Use the smallest nonnegative amount turning each member into its least rotation.

7. `page_slugs` Start with an empty string. Skip words already present as substrings. Otherwise append with greatest suffix to prefix overlap or prepend with greatest prefix to suffix overlap, choosing shorter result then lexicographically lesser result. Return (string, skipped indices).

8. `page_fonts` Keep a four-letter type case. For each joined character already present count a hit. On a miss insert it, first evicting if full the letter used farthest in the future (never beats any finite wait, alphabetically first breaks ties). Return (hits, eviction string, sorted final string).

9. `page_rivers` Left align the words as successive rows. A path starts at any cell and steps down one row to the same or adjacent column with the same letter. Return (longest cell count, start row, column sequence) preferring earliest row then least sequence, or (0,-1,()).

10. `page_islands` Left align words as rows. Connect equal letters sharing a side. For each connected component return (letter, cell count, perimeter in exposed sides including holes, smallest (row,column)). Sort by decreasing size then smallest cell.

11. `page_cuts` Split the joined text into three nonempty substrings. Minimize the sum of pairwise counts of distinct shared letters then the longest piece length. Return (minimum sum, longest length, all optimal cut offset pairs in sorted order), or (0,0,()).

12. `page_rows` Divide words into two columns, each preserving input order, allowing empty columns. Minimize absolute difference in total letters then difference in word counts (absolute). Return (both differences as a pair, left indices, right indices), choosing least left tuple on ties.

13. `page_plates` Pair words of equal length differing in exactly one position, using each index at most once. Maximize pair count then total letters of paired words. Return (sorted pairs, unpaired indices) choosing lexicographically least pair sequence. Smaller index comes first in each pair.

14. `page_initials` Find the shortest prefix of each word that is not a prefix of any other distinct input word. Return (prefixes in order using empty strings for impossible, sorted distinct impossible words, sum of prefix lengths including duplicates).

15. `page_window` Find shortest substrings of joined text containing each letter present at least twice, or once if it occurs only once globally. Return (length, all optimal starts, alphabetically first optimal substring), or (0,(),"").

16. `page_codes` Build a binary code tree on joined letter frequencies. Repeatedly remove the two nodes smallest by weight then sorted letter string, combining by summed weight and union. Prefix first child's codes with 0 and second's with 1. Return (sorted (letter, bit string) pairs, encoded text), using code 0 for a lone letter.

17. `page_dictionary` Starting with all single lowercase letters, repeatedly consume the longest known prefix of remaining joined text. Add that prefix plus the next character if available. Return (consumed strings, added strings, sum of dictionary sizes immediately after each step).

18. `page_bleed` In each simultaneous round erase every maximal run of at least two equal adjacent characters in joined text, closing gaps. Repeat to stability. Return (final string, sequence of rounds each listing erased run strings left to right, total erased letters).

19. `page_probes` For each word, find the shortest nonempty substring occurring in no other input position's word. Prefer most occurrences in this word counting overlaps then earliest start. Return one (substring, start, count) per word, or ("",-1,0) where impossible.

20. `page_glue` Repeatedly merge the adjacent pair with greatest positive suffix of left matching prefix of right, preferring the shortest merged result then leftmost pair. Keep one copy of the overlap. Return (remaining words, sequence of (current left index, overlap length)).

21. `page_strips` Treat words as strips left aligned. Find a largest rectangle of occupied cells on consecutive rows and columns containing no repeated letter in any individual row segment. Return (area, top, left, height, width), minimizing remaining fields in order on ties, or (0,-1,-1,0,0).

22. `page_ladder` Connect distinct words if deleting one character from either yields the other. For each connected component return (sorted words, edge count, diameter in edges by shortest paths). Order components by smallest word.

23. `page_centers` For each adjacent pair find a longest common subsequence of characters. Prefer lexicographically smallest string. Return (these strings including empty, sum of lengths, indices of left words achieving maximum length including ties).

24. `page_ink` Select a smallest subset of words covering every observed letter. Minimize total selected letters next, then index sequence. Return (indices, string of newly covered letters sorted within each step and concatenated, number of subsets tying on both numeric criteria).

25. `page_bundle` Start with one bundle per word. Repeatedly merge two adjacent bundles minimizing their combined letters, then their difference in letters (absolute), then left index. Return (total merge cost in combined letters, original exclusive end pairs of merged children in time order, merge count per original word).

26. `page_sorter` In alternating passes compare disjoint adjacent pairs starting at index 0 then 1 then 0 and so on. Swap if right word precedes left alphabetically. Stop as soon as sorted after a pass or initially. Return (swap counts per pass, original indices in final order, greatest absolute displacement).

27. `page_tiles` For each word count all ways to spell it by concatenating two or more dictionary entries with reuse allowed. The dictionary is the set of earlier words. Return a sequence of (count, fewest-piece spelling as a tuple), choosing least tuple on ties and () if impossible.

28. `page_blocks` Find each maximal stretch of consecutive words whose combined letters can be rearranged into a palindrome. Maximal means no strictly containing stretch also qualifies. Return (start, exclusive end, least palindrome) per stretch sorted by start.

29. `page_cycles` Sort every cyclic left rotation of joined text by resulting string then shift. Read their last letters in order. Return (that string, rank of unshifted text, runs of equal adjacent letters in that string as (letter, count)), using rank -1 for empty.

30. `page_gutters` Break into consecutive lines of at most 9 characters counting single spaces between words. Minimize line count then number of vertically aligned spaces summed over adjacent left-aligned line pairs then exclusive line end sequence. Return (line count, alignment count, ends).
